# OSINT resources & further reading

A curated list of free and open-source OSINT tools, as background for this project and as examples for a talk or
thesis. It is split into **legitimate/free**, **open source**, and the **grey/black market** - the last group is
listed so you can *recognise* it, not use it. The guiding idea: the same technique can be fine or harmful; the
difference is the **source** of the data, the **scale**, and whether there is **consent and accountability**.

## Which of these inspired this dashboard

| This dashboard's tool | Inspired by / uses |
|---|---|
| Username search | Sherlock, Maigret (site lists, MIT) |
| Metadata extractor | ExifTool |
| Account check | holehe |
| Email breach / Password breach | Have I Been Pwned, XposedOrNot |
| Domain recon / subdomains | theHarvester, Amass, crt.sh |
| IP lookup (open ports) | Shodan (free InternetDB) |
| PFP cross-check | perceptual hashing (pHash/dHash) |

## Legitimate & free (safe to demo)

- **Have I Been Pwned** — haveibeenpwned.com — which breaches an email is in; Pwned Passwords uses k-anonymity.
- **XposedOrNot** — xposedornot.com — free breach lookup, no key.
- **Mozilla Monitor** — monitor.mozilla.org — consumer front-end for breach data.
- **crt.sh** — certificate transparency search (subdomains).
- **Shodan** — shodan.io — device/service search; free InternetDB endpoint for open ports.
- **Wayback Machine** — web.archive.org — historical snapshots.
- **Yandex Images / Google Lens / TinEye** — reverse image search.
- **WhatsMyName** — whatsmyname.app — username enumeration (web).
- **DNSdumpster / ViewDNS.info** — DNS and domain recon in the browser.

## Open source (code on GitHub)

- **Sherlock** — username across ~400 sites (MIT).
- **Maigret** — username across ~3000 sites, with a report (MIT).
- **holehe** — which services an email is registered on.
- **h8mail** — email → breaches/combolists (can use free or paid sources).
- **theHarvester** — emails, subdomains and hosts of a domain.
- **Amass** (OWASP) / **Subfinder** — subdomain enumeration.
- **PhoneInfoga** — phone number OSINT.
- **SpiderFoot** — automated OSINT platform with 200+ modules (web UI).
- **Recon-ng** — modular recon framework.
- **ExifTool** — the standard for file metadata.
- **Intelligence X SDK** — an open-source *client* for the IntelX API (the client is free; the leak archive behind it
  is the paid, grey part - a clear example of "tool vs data").

## Collections to reference

- **OSINT Framework** — osintframework.com — a large tree of tools per category.
- **Bellingcat's Online Investigation Toolkit** — curated list from the investigative-journalism collective.
- **IntelTechniques** — inteltechniques.com — tools plus Michael Bazzell's book *Open Source Intelligence Techniques*.

## Grey / black market — recognise, do not use

These return the **actual leaked passwords / stealer-log contents** behind an email. Their source is stolen data and
they work against anyone, which is exactly the line this dashboard does not cross. Name them in a talk as examples of
the commercial grey/black market; do not run them against real people.

- **DeHashed**, **Snusbase**, **LeakCheck** — paid breach search engines that also return passwords; partly used by
  pentesters and journalists, but legally and ethically on the edge.
- **Intelligence X (IntelX)** — leak/paste/darkweb search; limited free tier, paid for full content.
- **OpenArchive / "OVERWATCH"** — anonymous operator, crypto-only payments, markets itself as "no logs" while its own
  terms say every search is logged. A textbook example of the anonymous end of this market.

## The line this project holds

- Only free, public and lawful sources.
- Shows *that* someone is exposed (which breach, which data type), never the leaked passwords of others.
- No face-recognition search (reverse *image* only), no credential dumps, no anti-bot evasion for scraping at scale.
- A disclaimer in the UI, clear rate limits and a clear User-Agent on every outgoing request.

> The difference between research and harm is rarely the technique. It is scale, target and consent.
