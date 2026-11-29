# Metadata extractor (variant op exiftool): lees metadata uit afbeeldingen, PDF en docx,
# en maak een "schone" kopie zonder metadata.
import io
import logging
import re
import zipfile
import xml.etree.ElementTree as ET  # Python 3.12 + expat >= 2.6 beschermt tegen "billion laughs"
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from PIL import ExifTags, Image, ImageOps, UnidentifiedImageError
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError

import config
import history

router = APIRouter()
logging.getLogger("pypdf").setLevel(logging.ERROR)  # houd de terminal schoon bij kapotte PDF's

MAX_BYTES = config.MAX_UPLOAD_MB * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 50_000_000  # bescherming tegen "decompression bombs"

# Toegelaten extensies -> soort bestand, en de "magic bytes" waarmee het bestand moet beginnen
ALLOWED = {".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image", ".pdf": "pdf", ".docx": "docx"}
MAGIC = {"image": (b"\xff\xd8\xff", b"\x89PNG", b"RIFF"), "pdf": (b"%PDF",), "docx": (b"PK\x03\x04",)}
MIME = {"image": "application/octet-stream", "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


async def read_upload(request: Request, file: UploadFile) -> tuple[str, bytes]:
    # Controleer grootte, extensie en inhoud voordat we iets parsen
    if int(request.headers.get("content-length", 0)) > MAX_BYTES + 1024 * 64:
        raise HTTPException(413, f"Bestand is te groot (max {config.MAX_UPLOAD_MB} MB).")
    kind = ALLOWED.get(Path(file.filename or "").suffix.lower())
    if not kind:
        raise HTTPException(415, "Bestandstype niet ondersteund. Toegelaten: jpg, png, webp, pdf, docx.")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, f"Bestand is te groot (max {config.MAX_UPLOAD_MB} MB).")
    if not data.startswith(MAGIC[kind]):
        raise HTTPException(415, "De inhoud van het bestand klopt niet met de extensie.")
    return kind, data


def clean_value(v):
    # Maak EXIF-waarden JSON-vriendelijk (bytes, breuken, tuples...)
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


def to_degrees(dms, ref) -> float | None:
    # GPS staat als (graden, minuten, seconden); omzetten naar decimale graden
    try:
        deg = float(dms[0]) + float(dms[1]) / 60 + float(dms[2]) / 3600
    except (TypeError, ValueError, IndexError, ZeroDivisionError):
        return None
    return round(-deg if ref in ("S", "W") else deg, 6)


# ---------- extractie ----------

def image_metadata(data: bytes) -> tuple[dict, dict | None]:
    img = Image.open(io.BytesIO(data))
    sections = {"Afbeelding": {"formaat": img.format, "modus": img.mode, "breedte": img.width, "hoogte": img.height}}

    exif = img.getexif()
    # Basis-tags (camera, software, datum...) zonder de interne pointers naar sub-IFD's
    base = {ExifTags.TAGS.get(k, hex(k)): clean_value(v) for k, v in exif.items() if k not in (0x8769, 0x8825)}
    details = {ExifTags.TAGS.get(k, hex(k)): clean_value(v) for k, v in exif.get_ifd(ExifTags.IFD.Exif).items()}
    gps_raw = {ExifTags.GPSTAGS.get(k, hex(k)): v for k, v in exif.get_ifd(ExifTags.IFD.GPSInfo).items()}
    if base:
        sections["EXIF"] = base
    if details:
        sections["EXIF details"] = details
    if gps_raw:
        sections["GPS"] = {k: clean_value(v) for k, v in gps_raw.items()}

    # Andere ingebedde info (PNG-tekst, DPI, ICC-kleurprofiel...)
    other = {k: clean_value(v) for k, v in img.info.items() if k not in ("exif", "icc_profile", "xmp")}
    if "icc_profile" in img.info:
        other["icc_profile"] = f"<{len(img.info['icc_profile'])} bytes>"
    if "xmp" in img.info:
        other["xmp"] = f"<{len(img.info['xmp'])} bytes>"
    if other:
        sections["Overig"] = other

    gps = None
    if "GPSLatitude" in gps_raw and "GPSLongitude" in gps_raw:
        lat = to_degrees(gps_raw["GPSLatitude"], gps_raw.get("GPSLatitudeRef"))
        lon = to_degrees(gps_raw["GPSLongitude"], gps_raw.get("GPSLongitudeRef"))
        if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
            gps = {"lat": lat, "lon": lon}
    return sections, gps


def pdf_metadata(data: bytes) -> dict:
    reader = PdfReader(io.BytesIO(data))
    sections = {"PDF": {"versie": reader.pdf_header.lstrip("%"), "versleuteld": reader.is_encrypted}}
    if reader.is_encrypted and not reader.decrypt(""):
        sections["PDF"]["opmerking"] = "Beveiligd met wachtwoord: metadata niet leesbaar."
        return sections
    sections["PDF"]["pagina's"] = len(reader.pages)
    if reader.metadata:
        sections["Document info"] = {k.lstrip("/"): clean_value(str(v)) for k, v in reader.metadata.items()}
    try:
        xmp = reader.xmp_metadata
        if xmp:
            fields = {"maker": xmp.dc_creator, "titel": xmp.dc_title, "tool": xmp.xmp_creator_tool,
                      "producer": xmp.pdf_producer, "aangemaakt": xmp.xmp_create_date, "gewijzigd": xmp.xmp_modify_date}
            sections["XMP"] = {k: clean_value(str(v)) for k, v in fields.items() if v}
    except Exception:
        pass  # kapotte XMP negeren we gewoon
    return sections


def docx_metadata(data: bytes) -> dict:
    sections = {}
    with open_docx(data) as z:
        for name, label in (("docProps/core.xml", "Kern (core)"), ("docProps/app.xml", "Applicatie (app)"),
                            ("docProps/custom.xml", "Eigen velden (custom)")):
            if name not in z.namelist():
                continue
            if z.getinfo(name).file_size > 1024 * 1024:  # zip-bomb bescherming
                continue
            root = ET.fromstring(z.read(name))
            values = {}
            for el in root:
                tag = el.tag.split("}")[-1]  # namespace weglaten
                if tag == "property":  # custom.xml: <property name="..."><vt:lpwstr>waarde</vt:lpwstr>
                    values[el.get("name")] = "".join(el.itertext())
                elif len(el) == 0 and el.text:
                    values[tag] = el.text
            if values:
                sections[label] = values
        sections["Bestand"] = {"bestanden in zip": len(z.namelist())}
    return sections


def open_docx(data: bytes) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise HTTPException(400, "Geen geldig docx-bestand.")
    if "word/document.xml" not in z.namelist():
        raise HTTPException(400, "Geen geldig docx-bestand (word/document.xml ontbreekt).")
    return z


# ---------- strippen ----------

def clean_image(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data))
    fmt = img.format
    # Eerst de oriëntatie toepassen, anders staat de foto zonder EXIF mogelijk gedraaid
    img = ImageOps.exif_transpose(img)
    out = io.BytesIO()
    # Pillow schrijft alleen metadata als je die expliciet meegeeft -> nu dus niets
    if fmt == "JPEG":
        img.convert("RGB" if img.mode not in ("RGB", "L") else img.mode).save(out, "JPEG", quality=95)
    else:
        img.save(out, fmt)
    return out.getvalue()


def clean_pdf(data: bytes) -> bytes:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise HTTPException(400, "Beveiligde PDF's kunnen niet opgeschoond worden.")
    writer = PdfWriter()
    for page in reader.pages:
        new_page = writer.add_page(page)
        new_page.pop("/Metadata", None)  # XMP per pagina verwijderen
    writer.metadata = None  # geen Document Info (auteur, producer, datums...)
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
# Velden in app.xml die iets over de maker/organisatie verraden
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
    # Alleen veilige tekens in de bestandsnaam van de download
    return re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)[:100] or "bestand"


@router.post("/metadata")
async def extract(request: Request, file: UploadFile = File(...)):
    kind, data = await read_upload(request, file)
    try:
        if kind == "image":
            sections, gps = image_metadata(data)
        else:
            sections, gps = (pdf_metadata(data) if kind == "pdf" else docx_metadata(data)), None
    except HTTPException:
        raise
    except Image.DecompressionBombError:
        raise HTTPException(400, "Afbeelding is te groot (te veel pixels).")
    except (UnidentifiedImageError, PdfReadError, ET.ParseError, zipfile.BadZipFile, OSError, ValueError):
        raise HTTPException(400, "Bestand kon niet gelezen worden (beschadigd of ongeldig).")
    history.add("metadata", safe_name(file.filename), f"{kind}, {len(sections)} secties" + (", GPS gevonden" if gps else ""))
    return {"filename": safe_name(file.filename), "kind": kind, "size": len(data), "sections": sections, "gps": gps}


@router.post("/metadata/clean")
async def clean(request: Request, file: UploadFile = File(...)):
    kind, data = await read_upload(request, file)
    try:
        cleaned = {"image": clean_image, "pdf": clean_pdf, "docx": clean_docx}[kind](data)
    except HTTPException:
        raise
    except Image.DecompressionBombError:
        raise HTTPException(400, "Afbeelding is te groot (te veel pixels).")
    except (UnidentifiedImageError, PdfReadError, zipfile.BadZipFile, OSError, ValueError):
        raise HTTPException(400, "Bestand kon niet opgeschoond worden (beschadigd of ongeldig).")
    filename = "clean_" + safe_name(file.filename)
    return Response(cleaned, media_type=MIME[kind], headers={"Content-Disposition": f'attachment; filename="{filename}"'})
