# Dork generator: builds ready-made search engine queries ("Google dorks") for a target.
# No requests are made here at all: we only build search links, the user decides what to open.
import re
from urllib.parse import quote_plus

import phonenumbers
from fastapi import APIRouter, HTTPException, Query

import history
import validate

router = APIRouter()

ENGINES = {
    "google": "https://www.google.com/search?q=",
    "bing": "https://www.bing.com/search?q=",
    "duckduckgo": "https://duckduckgo.com/?q=",
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)
PHONE_RE = re.compile(r"^\+?[0-9()\-.\s/]{6,25}$")


def detect_kind(target: str) -> str:
    # Guess what the user typed: email, phone, domain or a name/username
    if EMAIL_RE.fullmatch(target):
        return "email"
    if PHONE_RE.fullmatch(target) and sum(c.isdigit() for c in target) >= 6:
        return "phone"
    if "." in target and " " not in target:
        try:
            validate.domain(target)
            return "domain"
        except HTTPException:
            pass
    return "name"


def domain_dorks(d: str) -> list[tuple[str, str, str]]:
    return [
        ("Discovery", "Subdomains indexed by the search engine", f"site:*.{d} -site:www.{d}"),
        ("Discovery", "Everything indexed on the domain", f"site:{d}"),
        ("Files", "Office documents and PDFs", f"site:{d} (ext:pdf OR ext:doc OR ext:docx OR ext:xls OR ext:xlsx OR ext:ppt OR ext:pptx)"),
        ("Files", "Config, log, backup and database files", f"site:{d} (ext:env OR ext:log OR ext:sql OR ext:bak OR ext:conf OR ext:ini OR ext:old)"),
        ("Files", "Open directory listings", f'site:{d} intitle:"index of"'),
        ("Login", "Login and admin pages", f"site:{d} (inurl:login OR inurl:admin OR inurl:signin OR inurl:dashboard OR inurl:portal)"),
        ("Errors", "Error messages that leak information", f'site:{d} ("sql syntax" OR "warning: mysql" OR "stack trace" OR "fatal error")'),
        ("People", "Email addresses of the organisation", f'"@{d}" -site:{d}'),
        ("People", "Employees on LinkedIn", f'site:linkedin.com/in "{d.split(".")[0]}"'),
        ("Leaks", "Mentions on paste sites", f'(site:pastebin.com OR site:ghostbin.com OR site:justpaste.it) "{d}"'),
        ("Leaks", "Mentions in code on GitHub/GitLab", f'(site:github.com OR site:gitlab.com) "{d}"'),
        ("Mentions", "Mentions on other websites", f'"{d}" -site:{d}'),
        ("Mentions", "Discussions on Reddit", f'site:reddit.com "{d}"'),
    ]


def email_dorks(e: str) -> list[tuple[str, str, str]]:
    local, _, domain = e.partition("@")
    return [
        ("Mentions", "Exact email address anywhere", f'"{e}"'),
        ("Leaks", "Email on paste sites", f'(site:pastebin.com OR site:ghostbin.com OR site:justpaste.it) "{e}"'),
        ("Leaks", "Email in code on GitHub/GitLab", f'(site:github.com OR site:gitlab.com) "{e}"'),
        ("Files", "Email in documents and spreadsheets", f'"{e}" (filetype:pdf OR filetype:xlsx OR filetype:csv OR filetype:docx)'),
        ("Social", "Email on social media", f'"{e}" (site:facebook.com OR site:x.com OR site:twitter.com OR site:linkedin.com OR site:instagram.com)'),
        ("Username", "Local part as a username", f'"{local}" -"{e}"'),
        ("Domain", "Other addresses on the same domain", f'"@{domain}" -"{e}"'),
    ]


def name_dorks(n: str) -> list[tuple[str, str, str]]:
    q = f'"{n}"'
    return [
        ("Mentions", "Exact name/username anywhere", q),
        ("Mentions", "Name in page titles", f"intitle:{q}"),
        ("Social", "LinkedIn profiles", f"site:linkedin.com/in {q}"),
        ("Social", "X / Twitter", f"(site:x.com OR site:twitter.com) {q}"),
        ("Social", "Instagram, Facebook and TikTok", f"(site:instagram.com OR site:facebook.com OR site:tiktok.com) {q}"),
        ("Social", "Reddit posts and profiles", f"site:reddit.com {q}"),
        ("Dev", "GitHub, GitLab and Stack Overflow", f"(site:github.com OR site:gitlab.com OR site:stackoverflow.com) {q}"),
        ("Files", "Name in documents (CVs, reports...)", f"{q} (filetype:pdf OR filetype:docx OR filetype:pptx)"),
        ("Profiles", "Profile pages on any site", f"{q} (inurl:profile OR inurl:user OR inurl:member OR inurl:u)"),
        ("Leaks", "Name on paste sites", f"(site:pastebin.com OR site:justpaste.it) {q}"),
    ]


def phone_dorks(p: str) -> list[tuple[str, str, str]]:
    # Search the number in its different written forms (+32 470..., 0470 ..., 32470...)
    variants = {p.strip()}
    try:
        num = phonenumbers.parse(p, "BE")
        fmt = phonenumbers.PhoneNumberFormat
        variants |= {phonenumbers.format_number(num, f) for f in (fmt.E164, fmt.INTERNATIONAL, fmt.NATIONAL)}
        variants.add(phonenumbers.format_number(num, fmt.E164).lstrip("+"))
    except phonenumbers.NumberParseException:
        pass
    any_form = " OR ".join(f'"{v}"' for v in sorted(variants))
    return [
        ("Mentions", "Number in all its written forms", any_form),
        ("Social", "Number on social media", f"({any_form}) (site:facebook.com OR site:x.com OR site:linkedin.com OR site:instagram.com)"),
        ("Classifieds", "Number in ads and listings", f"({any_form}) (site:2dehands.be OR site:marktplaats.nl OR site:ebay.com OR site:craigslist.org)"),
        ("Files", "Number in documents", f"({any_form}) (filetype:pdf OR filetype:xlsx OR filetype:csv)"),
        ("Leaks", "Number on paste sites", f"({any_form}) (site:pastebin.com OR site:justpaste.it)"),
    ]


BUILDERS = {"domain": domain_dorks, "email": email_dorks, "name": name_dorks, "phone": phone_dorks}


@router.get("/dorks")
def dorks(target: str = Query(..., max_length=200), kind: str = Query("auto", max_length=10)):
    # Remove quotes and control characters: we put the target inside quotes ourselves
    target = re.sub(r'["\x00-\x1f]', "", target).strip()
    if not target:
        raise HTTPException(400, "Enter a domain, email, name/username or phone number.")
    kind = detect_kind(target) if kind == "auto" else kind
    if kind not in BUILDERS:
        raise HTTPException(400, "Unknown type. Use auto, domain, email, name or phone.")
    if kind == "domain":
        target = validate.domain(target)

    items = []
    for group, title, query in BUILDERS[kind](target):
        items.append({
            "group": group,
            "title": title,
            "query": query,
            "links": {name: base + quote_plus(query) for name, base in ENGINES.items()},
        })
    history.add("dorks", target, f"{len(items)} {kind} dorks")
    return {"target": target, "kind": kind, "count": len(items), "dorks": items}
