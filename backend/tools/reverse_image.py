# Reverse image search: find where an image appears online.
# Two modes: by public URL (we build a prefilled search link per engine) or by upload
# (we return each engine's "search by image" page, where you drop the same file - nothing is
# uploaded by this tool). The face search engine PimEyes is deliberately NOT included:
# finding every photo of a person's face is a stalking tool, not OSINT practice.
from urllib.parse import quote, urlparse

from fastapi import APIRouter, HTTPException, Query

import history
import validate

router = APIRouter()

# name, URL-search template ({} = the image url), the engine's upload page, what it's best at
ENGINES = [
    ("Google Lens", "https://lens.google.com/uploadbyurl?url={}", "https://lens.google.com/",
     "objects, products, landmarks, text in images"),
    ("Bing Visual Search", "https://www.bing.com/images/search?view=detailv2&iss=sbi&form=SBIVSP&sbisrc=UrlPaste&q=imgurl:{}",
     "https://www.bing.com/visualsearch", "similar images and shopping"),
    ("Yandex Images", "https://yandex.com/images/search?rpt=imageview&url={}", "https://yandex.com/images/",
     "places, buildings and similar scenes (often the strongest)"),
    ("TinEye", "https://tineye.com/search?url={}", "https://tineye.com/",
     "exact copies, edited versions and the OLDEST occurrence"),
    ("SauceNAO", "https://saucenao.com/search.php?url={}", "https://saucenao.com/",
     "artwork, anime and illustrations: finds the original artist"),
]

TIPS = [
    "Crop the image to the interesting part (a face, a sign, a building) and search again.",
    "TinEye can sort by 'oldest': that is often the original source of a photo.",
    "Yandex is usually the strongest for faces, places and buildings.",
    "A profile photo often has a public URL (right-click the picture -> 'Copy image address'): paste that above for one-click links.",
]


@router.get("/reverse-image")
def reverse_image(url: str = Query("", max_length=2000)):
    url = url.strip()
    if url:
        # URL mode: validate the host and build a prefilled search link per engine
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise HTTPException(400, "Enter a public image URL starting with http:// or https://.")
        if not validate.ip(parsed.hostname):
            validate.domain(parsed.hostname)  # raises a clear 400 error for weird hostnames
        encoded = quote(url, safe="")
        engines = [{"name": n, "best for": tip, "mode": "search", "link": search.format(encoded)}
                   for n, search, _upload, tip in ENGINES]
        history.add("reverse-image", url[:300], "by url")
    else:
        # Upload mode: link to each engine's "search by image" page (you drop the file there)
        engines = [{"name": n, "best for": tip, "mode": "upload", "link": upload}
                   for n, _search, upload, tip in ENGINES]
        history.add("reverse-image", "uploaded image", "by upload")
    return {"url": url or None, "engines": engines, "tips": TIPS}
