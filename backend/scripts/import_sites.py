# Import + validate username-search sites from Sherlock and Maigret (both MIT licensed).
#
#   cd backend
#   .venv\Scripts\python scripts\import_sites.py            (Linux/macOS: .venv/bin/python scripts/import_sites.py)
#   .venv\Scripts\python scripts\import_sites.py --limit 50 (quick test run, doesn't write anything)
#
# How it works:
# 1. Download the site lists of Sherlock and Maigret (plain JSON, only parsed, never executed).
# 2. Convert every site to our own format (see backend/data/sites.json).
# 3. Validate every site with two real requests:
#      - a username that is known to exist   -> must give "found"
#      - a username that surely doesn't exist -> must give "not_found"
#    Sites that are blocked with our honest User-Agent get one more try with browser headers.
# 4. Write sites.json: the hand-made sites (without "source") + every imported site that passed.
import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

import httpx  # noqa: E402

import net  # noqa: E402
from tools.username import check_site  # noqa: E402

SHERLOCK_URL = "https://raw.githubusercontent.com/sherlock-project/sherlock/master/sherlock_project/resources/data.json"
MAIGRET_URL = "https://raw.githubusercontent.com/soxoj/maigret/main/maigret/resources/data.json"
SITES_FILE = BACKEND / "data" / "sites.json"

# This is a school/portfolio project: no adult, dating or gambling sites
NSFW_TAGS = {"porn", "erotic", "dating", "nsfw", "adult", "webcam", "gambling"}

# Maigret tags -> our categories (first match wins)
CATEGORIES = [
    ("gaming", {"gaming"}),
    ("dev", {"coding", "tech", "hacking"}),
    ("media", {"music", "video", "streaming", "photo", "art", "movies", "anime", "books", "writing", "design", "blog"}),
    ("social", {"social", "networking", "messaging", "geosocial", "sharing", "mastodon", "lemmy"}),
    ("forum", {"forum", "discussion"}),
]
ORDER = ["social", "media", "dev", "gaming", "forum", "other"]

# Usernames that surely don't exist; the first one allowed by the site's regex is used
UNCLAIMED = ["noonewouldeverusethis7", "xq7zk2nobody91", "qzxkvnobodyhere"]


def category(tags) -> str:
    tags = set(tags or [])
    return next((cat for cat, keys in CATEGORIES if keys & tags), "other")


def url_key(url: str) -> str:
    # Normalised URL pattern, used to skip duplicates between the lists
    u = re.sub(r"^https?://", "", url.lower()).removeprefix("www.").rstrip("/")
    return u


def from_sherlock(name: str, v: dict, tags_by_name: dict) -> dict | None:
    if v.get("isNSFW") or v.get("request_method") in ("POST", "PUT") or v.get("request_payload"):
        return None
    site = {"name": name, "category": category(tags_by_name.get(name.lower())), "url": v["url"]}
    if v.get("urlProbe"):
        site["probe"] = v["urlProbe"]
    kind = v.get("errorType")
    if kind == "status_code":
        site["check"] = "status"
        codes = v.get("errorCode")
        if codes:
            site["not_found_codes"] = codes if isinstance(codes, list) else [codes]
    elif kind == "message" and v.get("errorMsg"):
        site["check"] = "message"
        site["absent"] = v["errorMsg"]
    elif kind == "response_url":
        site["check"] = "no_redirect"
    else:
        return None
    if v.get("regexCheck"):
        site["regex"] = v["regexCheck"]
    if v.get("headers"):
        site["headers"] = v["headers"]
    site.update(source="sherlock", claimed=v["username_claimed"])
    return site


def from_maigret(name: str, v: dict) -> dict | None:
    skip = ("disabled", "engine", "protection", "requestMethod", "requestPayload", "type", "activation")
    if any(v.get(k) for k in skip) or "alexaRank" not in v:
        return None  # only well-known, active sites with a normal GET check
    if set(v.get("tags", [])) & NSFW_TAGS:
        return None

    def fill(s: str) -> str:
        return (s.replace("{urlMain}", (v.get("urlMain") or "").rstrip("/"))
                 .replace("{urlSubpath}", v.get("urlSubpath") or "")
                 .replace("{username}", "{}"))

    if not v.get("url"):
        return None
    url = fill(v["url"])
    if "{" in url.replace("{}", "") or "{}" not in url:
        return None  # unresolved placeholders
    site = {"name": name, "category": category(v.get("tags")), "url": url}
    if v.get("urlProbe"):
        site["probe"] = fill(v["urlProbe"])
    kind = v.get("checkType")
    if kind == "status_code":
        site["check"] = "status"
    elif kind == "message" and (v.get("absenceStrs") or v.get("presenseStrs")):
        site["check"] = "message"
        if v.get("absenceStrs"):
            site["absent"] = v["absenceStrs"]
        if v.get("presenseStrs"):
            site["present"] = v["presenseStrs"]
    elif kind == "response_url":
        site["check"] = "no_redirect"
    else:
        return None
    if v.get("regexCheck"):
        site["regex"] = v["regexCheck"]
    if v.get("headers"):
        site["headers"] = v["headers"]
    site.update(source="maigret", claimed=v["usernameClaimed"])
    if v.get("usernameUnclaimed"):
        site["unclaimed"] = v["usernameUnclaimed"]
    return site


def candidates(sherlock: dict, maigret: dict, existing: list[dict]) -> list[dict]:
    sherlock.pop("$schema", None)
    msites = maigret["sites"]
    tags_by_name = {n.lower(): v.get("tags", []) for n, v in msites.items()}
    seen_names = {s["name"].lower() for s in existing}
    seen_urls = {url_key(s["url"]) for s in existing}
    out = []
    converted = [from_sherlock(n, v, tags_by_name) for n, v in sherlock.items()]
    converted += [from_maigret(n, v) for n, v in msites.items()]
    for site in converted:
        if not site:
            continue
        key = url_key(site["url"])
        if site["name"].lower() in seen_names or key in seen_urls:
            continue  # duplicate (hand-made sites always win, then Sherlock, then Maigret)
        seen_names.add(site["name"].lower())
        seen_urls.add(key)
        out.append(site)
    return out


def pick_unclaimed(site: dict) -> str | None:
    options = ([site["unclaimed"]] if site.get("unclaimed") else []) + UNCLAIMED
    return next((u for u in options if not site.get("regex") or re.search(site["regex"], u)), None)


def blocked(result: dict) -> bool:
    return result["status"] == "error" and ("blocked" in result["detail"] or "429" in result["detail"])


async def validate(site: dict, client, sem) -> tuple[dict, bool, str]:
    unclaimed = pick_unclaimed(site)
    if not unclaimed:
        return site, False, "no usable unclaimed name"

    async def run(s):
        return await asyncio.gather(check_site(client, sem, s, s["claimed"]), check_site(client, sem, s, unclaimed))

    try:
        good, bad = await run(site)
        if blocked(good) or blocked(bad):
            site = {**site, "browser": True}  # retry once as a regular browser
            good, bad = await run(site)
    except Exception as e:  # a broken probe URL etc. -> just reject the site
        return site, False, f"exception {type(e).__name__}"
    ok = good["status"] == "found" and bad["status"] == "not_found"
    return site, ok, f"claimed={good['status']}({good['detail']}) unclaimed={bad['status']}({bad['detail']})"


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="only test the first N candidates (no file is written)")
    parser.add_argument("--concurrency", type=int, default=40)
    args = parser.parse_args()

    existing_all = json.loads(SITES_FILE.read_text(encoding="utf-8"))
    manual = [s for s in existing_all if "source" not in s]  # hand-made sites are always kept

    print("[+] downloading Sherlock and Maigret site lists...")
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as c:
        sherlock = (await c.get(SHERLOCK_URL)).raise_for_status().json()
        maigret = (await c.get(MAIGRET_URL)).raise_for_status().json()

    todo = candidates(sherlock, maigret, manual)
    if args.limit:
        todo = todo[: args.limit]
    print(f"[+] {len(manual)} hand-made sites kept, {len(todo)} candidates to validate")

    sem = asyncio.Semaphore(args.concurrency)
    start = time.monotonic()
    passed, failed = [], []
    async with net.client(timeout=12) as client:
        tasks = [asyncio.create_task(validate(s, client, sem)) for s in todo]
        for i, task in enumerate(asyncio.as_completed(tasks), 1):
            site, ok, why = await task
            (passed if ok else failed).append((site, why))
            if i % 50 == 0 or i == len(tasks):
                print(f"    {i}/{len(tasks)} checked - {len(passed)} passed ({time.monotonic() - start:.0f}s)", flush=True)

    print(f"[+] {len(passed)} passed, {len(failed)} rejected")
    if args.limit:
        for site, why in failed[:30]:
            print(f"    rejected {site['name']}: {why}")
        print("[i] --limit used: sites.json was not changed")
        return

    sites = manual + [s for s, _ in passed]
    sites.sort(key=lambda s: (ORDER.index(s.get("category", "other")) if s.get("category") in ORDER else len(ORDER), s["name"].lower()))
    SITES_FILE.write_text("[\n" + ",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in sites) + "\n]\n",
                          encoding="utf-8", newline="\n")
    counts = {c: sum(s.get("category") == c for s in sites) for c in ORDER}
    print(f"[ok] wrote {len(sites)} sites to {SITES_FILE.name}: {counts}")


if __name__ == "__main__":
    asyncio.run(main())
