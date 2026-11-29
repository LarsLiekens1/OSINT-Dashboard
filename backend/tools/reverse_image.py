# Reverse image search: build links to search engines that find where an image appears online.
# No request is made here: we only build links. The face search engine PimEyes is deliberately
# NOT included: finding every photo of a person's face is a stalking tool, not OSINT practice.
from urllib.parse import quote, urlparse

from fastapi import APIRouter, HTTPException, Query

import history
import validate

router = APIRouter()

ENGINES = [
    ("Google Lens", "https://lens.google.com/uploadbyurl?url={}", "objects, products, landmarks, text in images"),
    ("Bing Visual Search", "https://www.bing.com/images/search?view=detailv2&iss=sbi&form=SBIVSP&sbisrc=UrlPaste&q=imgurl:{}",
     "similar images and shopping"),
    ("Yandex Images", "https://yandex.com/images/search?rpt=imageview&url={}", "places, buildings and similar scenes (often the strongest)"),
    ("TinEye", "https://tineye.com/search?url={}", "exact copies, edited versions and the OLDEST occurrence"),
    ("SauceNAO", "https://saucenao.com/search.php?url={}", "artwork, anime and illustrations: finds the original artist"),
]


@router.get("/reverse-image")
def reverse_image(url: str = Query(..., max_length=2000)):
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(400, "Enter a public image URL starting with http:// or https://.")
    if not validate.ip(parsed.hostname):
        validate.domain(parsed.hostname)  # raises a clear 400 error for weird hostnames
    encoded = quote(url, safe="")
    history.add("reverse-image", url[:300], f"{len(ENGINES)} search engines")
    return {
        "url": url,
        "engines": [{"name": n, "best for": tip, "link": tpl.format(encoded)} for n, tpl, tip in ENGINES],
        "tips": [
            "Crop the image to the interesting part (a face, a sign, a building) and search again.",
            "TinEye can sort by 'oldest': that is often the original source of a photo.",
            "For a local file: open the engine and use its upload button (files are not sent from this tool).",
        ],
    }
