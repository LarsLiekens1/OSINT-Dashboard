# Metadata extractor (inspired by exiftool): read metadata from images (incl. iPhone HEIC),
# videos (MP4/MOV), PDF and docx, find GPS locations, and create a "clean" copy without metadata.
import asyncio
import io
import logging
import re
import time
import zipfile
import xml.etree.ElementTree as ET  # Python 3.12 + expat >= 2.6 protects against "billion laughs"
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pillow_heif
from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from PIL import ExifTags, Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError

import config
import history
import net

router = APIRouter()
logging.getLogger("pypdf").setLevel(logging.ERROR)  # keep the terminal clean on broken PDFs
pillow_heif.register_heif_opener()  # lets Pillow open HEIC/HEIF (default photo format on iPhones)

MAX_BYTES = config.MAX_UPLOAD_MB * 1024 * 1024
MAX_VIDEO_BYTES = config.MAX_VIDEO_MB * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 50_000_000  # protection against "decompression bombs"

# Allowed extensions -> file kind
ALLOWED = {
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image", ".heic": "image", ".heif": "image",
    ".mp4": "video", ".mov": "video", ".m4v": "video",
    ".pdf": "pdf", ".docx": "docx",
}
MIME = {"image": "application/octet-stream", "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def magic_ok(ext: str, data: bytes) -> bool:
    # The file must really be what its extension says ("magic bytes" at the start)
    if ext in (".jpg", ".jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".png":
        return data.startswith(b"\x89PNG")
    if ext == ".webp":
        return data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if ext in (".heic", ".heif", ".mp4", ".mov", ".m4v"):
        return data[4:8] in (b"ftyp", b"wide", b"moov")  # ISO base media file (MP4/MOV/HEIC family)
    if ext == ".pdf":
        return data.startswith(b"%PDF")
    if ext == ".docx":
        return data.startswith(b"PK\x03\x04")
    return False


async def read_upload(request: Request, file: UploadFile) -> tuple[str, str, bytes]:
    # Check extension, size and content before parsing anything
    ext = Path(file.filename or "").suffix.lower()
    kind = ALLOWED.get(ext)
    if not kind:
        raise HTTPException(415, "File type not supported. Allowed: jpg, png, webp, heic, mp4, mov, pdf, docx.")
    limit = MAX_VIDEO_BYTES if kind == "video" else MAX_BYTES
    too_big = f"File is too large (max {limit // (1024 * 1024)} MB)."
    if int(request.headers.get("content-length", 0)) > limit + 1024 * 64:
        raise HTTPException(413, too_big)
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, too_big)
    if not magic_ok(ext, data):
        raise HTTPException(415, "The file content does not match its extension.")
    return ext, kind, data


def clean_value(v):
    # Make EXIF values JSON-friendly (bytes, fractions, tuples...)
    if isinstance(v, bytes):
        text = v.decode("utf-8", "ignore").strip("\x00 ")
        return text if text.isprintable() and text else f"<{len(v)} bytes>"
    if isinstance(v, (tuple, list)):
        return [clean_value(x) for x in v][:50]
    if hasattr(v, "numerator") and not isinstance(v, int):
        return round(float(v), 6) if v.denominator else None
    if isinstance(v, str):
        return v.strip("\x00 ")[:500]
    return v


def valid_coords(lat, lon) -> bool:
    # (0, 0) is "Null Island": almost always a broken GPS fix, not a real location
    return lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat, lon) != (0, 0)


# ---------- GPS ----------

def to_degrees(dms, ref) -> float | None:
    # EXIF stores GPS as (degrees, minutes, seconds); convert to decimal degrees
    try:
        deg = float(dms[0]) + float(dms[1]) / 60 + float(dms[2]) / 3600
    except (TypeError, ValueError, IndexError, ZeroDivisionError):
        return None
    return round(-deg if ref in ("S", "W") else deg, 6)


def num(v) -> float | None:
    try:
        return round(float(v), 2)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def gps_from_exif(g: dict) -> dict | None:
    if "GPSLatitude" not in g or "GPSLongitude" not in g:
        return None
    lat = to_degrees(g["GPSLatitude"], g.get("GPSLatitudeRef"))
    lon = to_degrees(g["GPSLongitude"], g.get("GPSLongitudeRef"))
    if not valid_coords(lat, lon):
        return None
    gps = {"lat": lat, "lon": lon, "source": "EXIF"}
    alt = num(g.get("GPSAltitude"))
    if alt is not None:
        gps["altitude (m)"] = -alt if g.get("GPSAltitudeRef") in (1, b"\x01") else alt
    if g.get("GPSDateStamp") and g.get("GPSTimeStamp"):
        try:
            h, m, s = (float(x) for x in g["GPSTimeStamp"])
            gps["gps time (UTC)"] = f"{str(g['GPSDateStamp']).replace(':', '-')} {int(h):02}:{int(m):02}:{int(s):02}"
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    direction = num(g.get("GPSImgDirection"))
    if direction is not None:
        gps["camera direction (°)"] = direction
    speed = num(g.get("GPSSpeed"))
    if speed is not None:
        gps["speed"] = f"{speed} {({'K': 'km/h', 'M': 'mph', 'N': 'knots'}).get(g.get('GPSSpeedRef'), '')}".strip()
    return gps


def xmp_coord(value: str) -> float | None:
    # XMP writes GPS as "50,52.788N" (degrees,minutes) or "50,52,47.28N" (degrees,minutes,seconds)
    m = re.fullmatch(r"\s*(\d+),(\d+(?:\.\d+)?)(?:,(\d+(?:\.\d+)?))?([NSEW])\s*", value)
    if not m:
        return None
    deg = float(m[1]) + float(m[2]) / 60 + float(m[3] or 0) / 3600
    return round(-deg if m[4] in "SW" else deg, 6)


def gps_from_xmp(xmp: bytes | str | None) -> dict | None:
    if not xmp:
        return None
    text = xmp.decode("utf-8", "ignore") if isinstance(xmp, bytes) else xmp
    found = {}
    for tag in ("GPSLatitude", "GPSLongitude"):
        # Both attribute style (exif:GPSLatitude="...") and element style (<exif:GPSLatitude>...</...>)
        m = re.search(rf'exif:{tag}="([^"]+)"', text) or re.search(rf"<exif:{tag}>([^<]+)</exif:{tag}>", text)
        if m:
            found[tag] = xmp_coord(m[1])
    lat, lon = found.get("GPSLatitude"), found.get("GPSLongitude")
    return {"lat": lat, "lon": lon, "source": "XMP"} if valid_coords(lat, lon) else None


# ISO 6709 location string used in videos, e.g. "+50.8798+004.7005+012.000/"
ISO6709 = re.compile(rb"([+-]\d{1,2}\.\d{2,})([+-]\d{1,3}\.\d{2,})([+-]\d+(?:\.\d+)?)?(?:CRS[^/]{0,40})?/")


def gps_from_iso6709(blob: bytes) -> dict | None:
    m = ISO6709.search(blob)
    if not m:
        return None
    lat, lon = round(float(m[1]), 6), round(float(m[2]), 6)
    if not valid_coords(lat, lon):
        return None
    gps = {"lat": lat, "lon": lon, "source": "video (ISO 6709)"}
    if m[3]:
        gps["altitude (m)"] = round(float(m[3]), 1)
    return gps


# Reverse geocoding: coordinates -> address via OpenStreetMap Nominatim (free, max 1 request/second)
_nominatim_lock = asyncio.Lock()
_nominatim_last = 0.0


async def address(lat: float, lon: float) -> str | None:
    global _nominatim_last
    async with _nominatim_lock:
        wait = 1.0 - (time.monotonic() - _nominatim_last)
        if wait > 0:
            await asyncio.sleep(wait)  # respect Nominatim's usage policy
        _nominatim_last = time.monotonic()
        try:
            d = await net.get_json("https://nominatim.openstreetmap.org/reverse",
                                   params={"format": "jsonv2", "lat": lat, "lon": lon, "zoom": 18, "accept-language": "en"})
        except HTTPException:
            return None
    return d.get("display_name")


# ---------- extraction ----------

def image_metadata(data: bytes) -> tuple[dict, dict | None]:
    img = Image.open(io.BytesIO(data))
    sections = {"Image": {"format": img.format, "mode": img.mode, "width": img.width, "height": img.height}}

    exif = img.getexif()
    # Base tags (camera, software, date...) without the internal pointers to sub-IFDs
    base = {ExifTags.TAGS.get(k, hex(k)): clean_value(v) for k, v in exif.items() if k not in (0x8769, 0x8825)}
    details = {ExifTags.TAGS.get(k, hex(k)): clean_value(v) for k, v in exif.get_ifd(ExifTags.IFD.Exif).items()}
    gps_raw = {ExifTags.GPSTAGS.get(k, hex(k)): v for k, v in exif.get_ifd(ExifTags.IFD.GPSInfo).items()}
    if base:
        sections["EXIF"] = base
    if details:
        sections["EXIF details"] = details
    if gps_raw:
        sections["GPS (raw)"] = {k: clean_value(v) for k, v in gps_raw.items()}

    # Other embedded info (PNG text, DPI, ICC colour profile...)
    xmp = img.info.get("xmp")
    other = {k: clean_value(v) for k, v in img.info.items() if k not in ("exif", "icc_profile", "xmp")}
    if "icc_profile" in img.info:
        other["icc_profile"] = f"<{len(img.info['icc_profile'])} bytes>"
    if xmp:
        other["xmp"] = f"<{len(xmp)} bytes>"
    if other:
        sections["Other"] = other

    # GPS from EXIF first, XMP as fallback
    return sections, gps_from_exif(gps_raw) or gps_from_xmp(xmp)


def mp4_boxes(data: bytes, start: int = 0, end: int | None = None):
    # Walk the boxes ("atoms") of an MP4/MOV file: [size][type][content]...
    pos, end = start, len(data) if end is None else end
    while pos + 8 <= end:
        size = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8].decode("latin-1")
        header = 8
        if size == 1:  # 64-bit size
            size = int.from_bytes(data[pos + 8:pos + 16], "big")
            header = 16
        elif size == 0:  # box runs until the end of the file
            size = end - pos
        if size < header:
            return
        yield kind, pos + header, min(pos + size, end)
        pos += size


def video_metadata(data: bytes) -> tuple[dict, dict | None]:
    info = {"container": data[8:12].decode("latin-1").strip() or None, "size (MB)": round(len(data) / 1048576, 1)}
    moov = next(((s, e) for kind, s, e in mp4_boxes(data) if kind == "moov"), None)
    if not moov:
        return {"Video": {**info, "note": "No 'moov' box found: metadata not readable."}}, None

    # mvhd = movie header: creation date and duration
    mvhd = next(((s, e) for kind, s, e in mp4_boxes(data, *moov) if kind == "mvhd"), None)
    if mvhd:
        b = data[mvhd[0]:mvhd[1]]
        v1 = b[0] == 1
        created = int.from_bytes(b[4:12] if v1 else b[4:8], "big")
        scale = int.from_bytes(b[20:24] if v1 else b[12:16], "big")
        duration = int.from_bytes(b[24:32] if v1 else b[16:20], "big")
        if created:  # seconds since 1904-01-01 (QuickTime epoch), in UTC
            info["recorded (UTC)"] = (datetime(1904, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=created)).strftime("%Y-%m-%d %H:%M:%S")
        if scale:
            info["duration (s)"] = round(duration / scale, 1)

    # Android (©xyz box) and iPhone (com.apple.quicktime.location.ISO6709) both store the
    # location as an ISO 6709 text string somewhere inside the moov box
    return {"Video": info}, gps_from_iso6709(data[moov[0]:moov[1]])


def pdf_metadata(data: bytes) -> dict:
    reader = PdfReader(io.BytesIO(data))
    sections = {"PDF": {"version": reader.pdf_header.lstrip("%"), "encrypted": reader.is_encrypted}}
    if reader.is_encrypted and not reader.decrypt(""):
        sections["PDF"]["note"] = "Password protected: metadata not readable."
        return sections
    sections["PDF"]["pages"] = len(reader.pages)
    if reader.metadata:
        sections["Document info"] = {k.lstrip("/"): clean_value(str(v)) for k, v in reader.metadata.items()}
    try:
        xmp = reader.xmp_metadata
        if xmp:
            fields = {"creator": xmp.dc_creator, "title": xmp.dc_title, "tool": xmp.xmp_creator_tool,
                      "producer": xmp.pdf_producer, "created": xmp.xmp_create_date, "modified": xmp.xmp_modify_date}
            sections["XMP"] = {k: clean_value(str(v)) for k, v in fields.items() if v}
    except Exception:
        pass  # broken XMP is simply ignored
    return sections


def docx_metadata(data: bytes) -> dict:
    sections = {}
    with open_docx(data) as z:
        for name, label in (("docProps/core.xml", "Core properties"), ("docProps/app.xml", "Application"),
                            ("docProps/custom.xml", "Custom properties")):
            if name not in z.namelist():
                continue
            if z.getinfo(name).file_size > 1024 * 1024:  # zip bomb protection
                continue
            root = ET.fromstring(z.read(name))
            values = {}
            for el in root:
                tag = el.tag.split("}")[-1]  # drop the namespace
                if tag == "property":  # custom.xml: <property name="..."><vt:lpwstr>value</vt:lpwstr>
                    values[el.get("name")] = "".join(el.itertext())
                elif len(el) == 0 and el.text:
                    values[tag] = el.text
            if values:
                sections[label] = values
        sections["File"] = {"files in zip": len(z.namelist())}
    return sections


def open_docx(data: bytes) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise HTTPException(400, "Not a valid docx file.")
    if "word/document.xml" not in z.namelist():
        raise HTTPException(400, "Not a valid docx file (word/document.xml is missing).")
    return z


# ---------- stripping ----------

def clean_image(data: bytes) -> tuple[bytes, str]:
    # Returns (clean bytes, file extension)
    img = Image.open(io.BytesIO(data))
    fmt = img.format
    # Apply the orientation first, otherwise the photo may be rotated once EXIF is gone
    img = ImageOps.exif_transpose(img)
    out = io.BytesIO()
    # Pillow only writes metadata when you pass it explicitly -> so nothing is written.
    # HEIC is saved as JPEG: widely supported and guaranteed metadata-free.
    if fmt in ("JPEG", "HEIF"):
        img.convert("RGB" if img.mode not in ("RGB", "L") else img.mode).save(out, "JPEG", quality=95)
        return out.getvalue(), ".jpg"
    img.save(out, fmt)
    return out.getvalue(), "." + fmt.lower()


def clean_pdf(data: bytes) -> bytes:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise HTTPException(400, "Encrypted PDFs cannot be cleaned.")
    writer = PdfWriter()
    for page in reader.pages:
        new_page = writer.add_page(page)
        new_page.pop("/Metadata", None)  # remove per-page XMP
    writer.metadata = None  # no Document Info (author, producer, dates...)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


EMPTY_CORE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
              '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
              'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
              'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"/>')
EMPTY_CUSTOM = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"/>')
# Fields in app.xml that reveal something about the author/organisation
APP_FIELDS = re.compile(rb"<(Company|Manager|Template|HyperlinkBase|TotalTime)>.*?</\1>|<(Company|Manager|Template|HyperlinkBase)/>", re.S)


def clean_docx(data: bytes) -> bytes:
    out = io.BytesIO()
    with open_docx(data) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            content = src.read(item.filename)
            if item.filename == "docProps/core.xml":
                content = EMPTY_CORE.encode()
            elif item.filename == "docProps/custom.xml":
                content = EMPTY_CUSTOM.encode()
            elif item.filename == "docProps/app.xml":
                content = APP_FIELDS.sub(b"", content)
            dst.writestr(item.filename, content)
    return out.getvalue()


# ---------- endpoints ----------

def safe_name(name: str) -> str:
    # Only safe characters in the download file name
    return re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)[:100] or "file"


@router.post("/metadata")
async def extract(request: Request, file: UploadFile = File(...)):
    ext, kind, data = await read_upload(request, file)
    gps = None
    try:
        if kind == "image":
            sections, gps = image_metadata(data)
        elif kind == "video":
            sections, gps = video_metadata(data)
        elif kind == "pdf":
            sections = pdf_metadata(data)
        else:
            sections = docx_metadata(data)
    except HTTPException:
        raise
    except Image.DecompressionBombError:
        raise HTTPException(400, "Image is too large (too many pixels).")
    except (UnidentifiedImageError, PdfReadError, ET.ParseError, zipfile.BadZipFile, OSError, ValueError):
        raise HTTPException(400, "File could not be read (corrupt or invalid).")

    if gps:
        gps["address"] = await address(gps["lat"], gps["lon"])
    history.add("metadata", safe_name(file.filename), f"{kind}, {len(sections)} sections" + (", GPS found" if gps else ""))
    return {"filename": safe_name(file.filename), "kind": kind, "size": len(data), "sections": sections, "gps": gps}


@router.post("/metadata/clean")
async def clean(request: Request, file: UploadFile = File(...)):
    ext, kind, data = await read_upload(request, file)
    if kind == "video":
        raise HTTPException(400, "Cleaning videos is not supported. Tip: re-export the video or turn off location in the camera app.")
    try:
        if kind == "image":
            cleaned, ext = clean_image(data)
        else:
            cleaned = clean_pdf(data) if kind == "pdf" else clean_docx(data)
    except HTTPException:
        raise
    except Image.DecompressionBombError:
        raise HTTPException(400, "Image is too large (too many pixels).")
    except (UnidentifiedImageError, PdfReadError, zipfile.BadZipFile, OSError, ValueError):
        raise HTTPException(400, "File could not be cleaned (corrupt or invalid).")
    filename = "clean_" + Path(safe_name(file.filename)).stem + ext
    return Response(cleaned, media_type=MIME[kind], headers={"Content-Disposition": f'attachment; filename="{filename}"'})
