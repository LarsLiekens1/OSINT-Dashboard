# Profile picture cross-check: does a photo appear as the profile picture (avatar) of a
# username across other platforms? This confirms that same-named accounts are the same person.
#
# It uses a "perceptual hash" (dHash): a 64-bit fingerprint of the image that stays almost the
# same after resizing or recompression, so the SAME picture matches even at different sizes.
# It is NOT face recognition: it matches the exact image, not "this face anywhere". Platforms
# that hide their avatars behind a login (Instagram, TikTok, Facebook) cannot be checked.
import asyncio
import io

import httpx
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

import history
import net

router = APIRouter()

MAX_REF_BYTES = 10 * 1024 * 1024

# Platforms that expose a public avatar by username (free, no key).
# kind: "direct" = the URL is the image; "json" = fetch JSON, then read the avatar field (dotted path).
PLATFORMS = [
    {"name": "GitHub", "kind": "direct", "url": "https://github.com/{u}.png", "profile": "https://github.com/{u}"},
    {"name": "GitLab", "kind": "json", "api": "https://gitlab.com/api/v4/users?username={u}", "field": "[0].avatar_url", "profile": "https://gitlab.com/{u}"},
    {"name": "Bluesky", "kind": "json", "api": "https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor={u}.bsky.social", "field": "avatar", "profile": "https://bsky.app/profile/{u}.bsky.social"},
    {"name": "Mastodon", "kind": "json", "api": "https://mastodon.social/api/v1/accounts/lookup?acct={u}", "field": "avatar", "profile": "https://mastodon.social/@{u}"},
    {"name": "Chess.com", "kind": "json", "api": "https://api.chess.com/pub/player/{u}", "field": "avatar", "profile": "https://www.chess.com/member/{u}"},
    {"name": "Scratch", "kind": "json", "api": "https://api.scratch.mit.edu/users/{u}", "field": "profile.images.90x90", "profile": "https://scratch.mit.edu/users/{u}"},
]
# Avatar URLs that are clearly the platform's default/placeholder, not a real photo
DEFAULT_MARKERS = ("missing.png", "/identicons/", "gravatar.com/avatar/00000000", "d=mp", "default_avatar")


def dhash(data: bytes) -> int:
    # Grayscale, resize to 9x8, then for each row compare neighbouring pixels -> 64 bits
    img = Image.open(io.BytesIO(data)).convert("L").resize((9, 8), Image.LANCZOS)
    px = img.tobytes()  # 72 bytes, row-major (one byte per pixel in mode "L")
    bits = 0
    for row in range(8):
        base = row * 9
        for col in range(8):
            bits = (bits << 1) | (1 if px[base + col] < px[base + col + 1] else 0)
    return bits


def distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def verdict(dist: int) -> str:
    if dist <= 8:
        return "match"       # same picture
    if dist <= 16:
        return "similar"     # likely the same, edited/cropped
    return "different"


def dig(obj, path: str):
    # Read a dotted path like "profile.images.90x90" or "[0].avatar_url"
    import re
    for part in re.findall(r"\w+|\[\d+\]", path):
        if part.startswith("["):
            obj = obj[int(part[1:-1])] if isinstance(obj, list) and len(obj) > int(part[1:-1]) else None
        else:
            obj = obj.get(part) if isinstance(obj, dict) else None
        if obj is None:
            return None
    return obj


async def fetch_bytes(client: httpx.AsyncClient, url: str) -> bytes | None:
    try:
        r = await client.get(url)
    except httpx.HTTPError:
        return None
    if r.status_code != 200 or "image" not in r.headers.get("content-type", "") or not r.content:
        return None
    if len(r.content) > 6 * 1024 * 1024:
        return None
    return r.content


async def check_platform(client: httpx.AsyncClient, plat: dict, username: str, ref_hash: int | None) -> dict:
    result = {"platform": plat["name"], "profile": plat["profile"].format(u=username)}
    # Find the avatar URL
    if plat["kind"] == "direct":
        avatar = plat["url"].format(u=username)
    else:
        try:
            r = await client.get(plat["api"].format(u=username))
            avatar = dig(r.json(), plat["field"]) if r.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            avatar = None
    if avatar and avatar.startswith("//"):
        avatar = "https:" + avatar
    if not avatar:
        result["status"] = "no_account"
        return result
    if any(m in avatar for m in DEFAULT_MARKERS):
        result["status"] = "default_avatar"
        result["avatar"] = avatar
        return result

    data = await fetch_bytes(client, avatar)
    if not data:
        result["status"] = "error"
        return result
    try:
        h = dhash(data)
    except (UnidentifiedImageError, OSError):
        result["status"] = "error"
        return result
    result["avatar"] = avatar
    result["hash"] = f"{h:016x}"
    result["_hash"] = h
    if ref_hash is not None:
        result["distance"] = distance(ref_hash, h)
        result["status"] = verdict(result["distance"])
    else:
        result["status"] = "found"
    return result


@router.post("/pfp")
async def pfp_check(
    username: str = Form(..., max_length=40),
    ref_url: str = Form(""),
    file: UploadFile | None = File(None),
):
    username = username.strip().lstrip("@")
    import re
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", username):
        raise HTTPException(400, "Enter a valid username (letters, digits, dot, _ and -).")

    # Reference image: from the uploaded file or a URL (e.g. the Instagram photo's address)
    ref_hash = None
    ref_bytes = None
    if file is not None:
        ref_bytes = await file.read(MAX_REF_BYTES + 1)
        if len(ref_bytes) > MAX_REF_BYTES:
            raise HTTPException(413, "Reference image is too large (max 10 MB).")
    elif ref_url.strip():
        async with net.client(timeout=12) as client:
            ref_bytes = await fetch_bytes(client, ref_url.strip())
        if not ref_bytes:
            raise HTTPException(400, "Could not load the reference image from that URL.")
    if ref_bytes:
        try:
            ref_hash = dhash(ref_bytes)
        except (UnidentifiedImageError, OSError):
            raise HTTPException(400, "The reference image could not be read (not a valid image).")

    # Check every platform in parallel
    async with net.client(timeout=12) as client:
        results = await asyncio.gather(*(check_platform(client, p, username, ref_hash) for p in PLATFORMS))

    # Cluster the fetched avatars among themselves: which platforms share the same picture?
    found = [r for r in results if "_hash" in r]
    clusters = []
    for r in found:
        placed = False
        for cl in clusters:
            if distance(cl["hash"], r["_hash"]) <= 8:
                cl["platforms"].append(r["platform"])
                placed = True
                break
        if not placed:
            clusters.append({"hash": r["_hash"], "platforms": [r["platform"]]})
    shared = [c["platforms"] for c in clusters if len(c["platforms"]) > 1]

    for r in results:
        r.pop("_hash", None)
    matches = [r["platform"] for r in results if r.get("status") == "match"]
    summary = (f"{len(matches)} match(es): {', '.join(matches)}" if matches
               else f"no matches across {len(PLATFORMS)} platforms")
    history.add("pfp", username + (" (with reference)" if ref_hash is not None else ""), summary)

    return {
        "username": username,
        "has_reference": ref_hash is not None,
        "reference_hash": f"{ref_hash:016x}" if ref_hash is not None else None,
        "ref_url": ref_url.strip() or None,
        "checked": len(PLATFORMS),
        "matches": matches,
        "shared_avatars": shared,  # platforms that use the same picture as each other
        "results": results,
    }
