# OSINT Dashboard

```
  ____  _____ _____ _   _ _______
 / __ \/ ____|_   _| \ | |__   __|
| |  | | (___   | | |  \| |  | |
| |  | |\___ \  | | | . ` |  | |
| |__| |____) |_| |_| |\  |  | |
 \____/|_____/|_____|_| \_|  |_|   D A S H B O A R D
```

A self-built **OSINT dashboard**: one web application with twenty-four OSINT tools, each on its own page, grouped in
*Casework*, *People & accounts*, *Infrastructure*, *Files & images* and *Search & money*.
I wrote all the tools myself, inspired by well-known tools such as Sherlock and exiftool.

**Stack:** Python 3.12 · FastAPI · httpx (async) · SQLite · React · Vite · Tailwind · Leaflet · Docker

![Home](docs/screenshots/home.png)

> **Disclaimer:** only use these tools for your own research, with the consent of the person involved, or for
> educational purposes. Respect privacy, the law and the terms of service of the services you query.

---

## Features

| Tool | What it does | Source (free) |
|---|---|---|
| ***Casework*** | | |
| **Investigation board** | A detective corkboard: pin people, accounts, photos and notes, connect them with labelled strings; saved locally | Local SQLite |
| ***People & accounts*** | | |
| **Username search** | Searches a username on 470 validated sites (incl. Instagram, TikTok, X, YouTube, Twitch, Threads, Pinterest, Mastodon, GitHub) with live results, generates username variants from a real name, downloadable report | The sites themselves; list partly imported from Sherlock & Maigret |
| **GitHub OSINT** | Profile, email addresses from commits, the real timezone from git, activity pattern per hour/weekday | GitHub API (optional free token) |
| **Account check** | On which services an email is registered (silent checks, no reset emails) + public Gravatar profile | Spotify, WordPress, Adobe, Gravatar |
| **Email check** | Format, MX records, disposable domain, free provider, role address | DNS + local list |
| **Email breach** | Which known data breaches an email appears in, when, and what data leaked (never the passwords) | XposedOrNot |
| **Password breach** | Checks whether a password has been leaked, using k-anonymity | Have I Been Pwned |
| **Phone info** | Country, type, original carrier, validity, timezone, formats | Local (phonenumbers) |
| **Email headers** | Parse raw email headers: delivery path, origin IP, SPF/DKIM/DMARC and spoofing signals | Local (offline parsing) |
| **Discord OSINT** | Creation date from a Discord ID, the server behind an invite, online members via the public widget | Discord public API |
| **Breach demo** | Shows what combolists and stealer logs look like, using fictional sample data (for presentations) | Local (synthetic data) |
| ***Infrastructure*** | | |
| **Domain recon** | WHOIS, DNS, subdomains, security headers, robots.txt/security.txt, favicon hash, breaches of the domain | RDAP / WHOIS, DNS, crt.sh, the website, XposedOrNot |
| **IP lookup** | Geolocation, ASN/ISP, reverse DNS, open ports, detected software and possible CVEs, map | ip-api.com, Shodan InternetDB |
| **ASN lookup** | Which IP ranges an organisation owns, number of addresses, upstream providers | RIPEstat |
| **TLS certificate** | Issuer, validity and every hostname (SAN) a site's certificate covers | Direct TLS connection |
| **URL unshortener** | Expand a shortened link and show the full redirect chain without loading the page | Direct HTTP |
| **MAC lookup** | Manufacturer behind a MAC address, and whether it is a randomised address | macvendors.com + offline bit parsing |
| **Wayback lookup** | First snapshot and the 100 most recent snapshots of a URL | Wayback Machine (CDX API) |
| ***Files & images*** | | |
| **Metadata extractor** | Metadata and GPS location (with address and map) from photos incl. iPhone HEIC, videos (MP4/MOV), PDF and docx, plus downloading a cleaned version | Local (Pillow, pillow-heif, pypdf) + OpenStreetMap |
| **Reverse image** | Upload a photo or paste a URL to find where it appears online, plus GPS/camera clues from the file (no face search) | Google Lens, Bing, Yandex, TinEye, SauceNAO |
| **PFP cross-check** | Which platforms use the same profile picture as a username? Matches a photo against public avatars with a perceptual hash | GitHub, GitLab, Bluesky, Mastodon, Chess.com, Scratch |
| **Photo geolocation** | Verify a photo: sun position (for shadows) and historical weather for a place, date and time | Local sun math + Open-Meteo |
| ***Search & money*** | | |
| **Dork generator** | Ready-made Google/Bing/DuckDuckGo queries for a domain, email, name or phone number | None (only builds links) |
| **Crypto address** | Balance, value in EUR/USD and transactions of a Bitcoin or Ethereum address | mempool.space, Blockscout, CoinGecko |

Also included:
- **Search history** in SQLite: filter, delete single items, clear everything and search again. Passwords are never stored.
- **Export** of every result to JSON or CSV, with protection against CSV injection.
- **Clean error handling** for timeouts, rate limits and invalid input, with clear messages in the UI.
- **A tidy terminal:** an ASCII banner on startup and one coloured log line per request.

Everything is **free**: no paid APIs and no required API keys.

---

## Quick start (Windows)

Double-click **`start.bat`** in the project folder. The script:
1. creates the Python environment and installs all packages on the first run,
2. starts the backend and the frontend, each in its own window ("OSINT backend" and "OSINT frontend"),
3. waits until both are ready and opens http://localhost:5173 in your browser.

To stop, close the two windows.

## Installation (manual)

Requirements: **Python 3.12+** and **Node.js 20+**.

```bash
git clone https://github.com/LarsLiekens1/OSINT-Dashboard.git
cd OSINT-Dashboard
cp .env.example .env        # optional, every setting has a default
```

**Terminal 1: backend**

```bash
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt   # Linux/macOS: .venv/bin/python ...
.venv\Scripts\python run.py --reload
```

```
    ____  _____ _____ _   _ _______
   / __ \/ ____|_   _| \ | |__   __|
  ...
  +---------------------------------------+
  |  API      http://127.0.0.1:8000/api   |
  |  Docs     http://127.0.0.1:8000/docs  |
  |  Tools    23 loaded (+ board)          |
  +---------------------------------------+

  TIME      METHOD  STATUS    TOOK  PATH
  ------------------------------------------------------------
  14:11:09  GET     200     7051ms  /api/username/stream
```

**Terminal 2: frontend**

```bash
cd frontend
npm install
npm run dev
```

Then open **http://localhost:5173**. The automatic API documentation (Swagger) is at http://localhost:8000/docs.

## Installation with Docker

```bash
docker compose up -d --build
```

Then open **http://localhost:8080**. The frontend (nginx) forwards `/api` to the backend container. The backend is
not directly reachable from outside, and the history is stored in a Docker volume (`osint-db`).
View the logs with `docker compose logs -f backend`.

## Configuration (`.env`)

| Variable | Default | Description |
|---|---|---|
| `USER_AGENT` | `OSINT-Dashboard/1.0 (...)` | Clear User-Agent for all outgoing requests |
| `BROWSER_USER_AGENT` | Chrome on Windows | Only used for sites marked `"browser": true` |
| `HTTP_TIMEOUT` | `10` | Timeout per request (seconds) |
| `USERNAME_CONCURRENCY` | `25` | Max number of simultaneous requests in username search |
| `MAX_UPLOAD_MB` | `10` | Max upload size for photos and documents in the metadata tool |
| `MAX_VIDEO_MB` | `100` | Max upload size for videos in the metadata tool |
| `IPINFO_TOKEN` | *(empty)* | Optional: use ipinfo.io (HTTPS) instead of ip-api.com |
| `GITHUB_TOKEN` | *(empty)* | Optional free token: GitHub limit from 60 to 5000 requests/hour |
| `CORS_ORIGINS` | `http://localhost:5173` | Frontends allowed to call the API |
| `DASHBOARD_PASSWORD` | *(empty)* | Set a password to lock the whole dashboard (for a home-server deploy) |

---

## How each tool works

### Investigation board
![Investigation board](docs/screenshots/board.png)

A detective-style corkboard for keeping track of an investigation. Create a **case**, then pin **cards** on the board:
person, username, email, phone, domain, IP, account, photo, link, note or location. Drag cards around by their
coloured header, **connect** two cards with a labelled string ("owns", "same person", "registered"...), and edit the
label, notes and URL of each card. A photo card shows the image; many cards have a **pivot** link that opens the
matching tool (a username card → Username search, a domain card → Domain recon, ...).

Everything is saved immediately in the local SQLite database (cases, cards with their positions, and connections), so
the board is still there after a restart. A case can be exported to JSON or to a readable **Markdown report** (cards
grouped by type, with every connection listed) - handy as an appendix for a write-up.

Every other tool page has a floating **"+ board"** button: it pre-fills the card type and label from what you are
looking at (an IP on the IP page, a username on the username page, ...) and drops it onto the active case in one
click. That turns the dashboard into one workflow: search in a tool, pin the finding, connect the dots on the board.

### Username search
![Username search](docs/screenshots/username.png)

Every site is listed in `backend/data/sites.json` with a URL pattern and a detection method:
- `status`: if the profile exists, the status code is 200, otherwise 404.
- `message`: a specific text is on the page (`absent` = error text, `present` = profile text).
  In that text, `{}` is replaced by the username. Instagram and Threads, for example, always return HTTP 200, but
  only an existing profile has `(@name)` in the page title.
- `redirect`: non-existing profiles are redirected to a recognisable URL.
- `no_redirect`: the page is requested without following redirects; a real profile answers directly (2xx),
  a non-existing one redirects elsewhere.

Optional fields: `regex` (usernames the site allows; other names are skipped without a request), `headers`,
`not_found_codes`, and `claimed` / `unclaimed` (a username that exists / doesn't exist, used for validation).

**Importing from Sherlock and Maigret.** About 105 sites were added and tested by hand. The rest comes from the
open-source site lists of [Sherlock](https://github.com/sherlock-project/sherlock) and
[Maigret](https://github.com/soxoj/maigret) (both MIT, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
`backend/scripts/import_sites.py` downloads both lists, converts them to this format and **validates every site
with two real requests**: a username that is known to exist must give "found", a made-up one must give "not found".
Of 660 candidates, 366 passed; the rest gave false positives, were blocked or were broken. NSFW, dating and gambling
sites, disabled sites and thousands of small forum engines are skipped. Refresh the list any time with:

```bash
cd backend
.venv\Scripts\python scripts\import_sites.py
```

Where possible, a public API (`probe`) is used instead of the HTML page, because it is more reliable.
Extra `headers` can be set per site (e.g. a cookie to skip the YouTube consent page). By default every request uses
an honest User-Agent; a few sites that block bots are marked `"browser": true` and get regular browser headers.

All requests run **asynchronously** with `httpx`, with an `asyncio.Semaphore` as the concurrency limit. Each result is
sent to the browser immediately via **Server-Sent Events**. On top of that there is a limit of 5 searches per minute
per client, so the sites don't get spammed.

> I validated the site list with a made-up name ("not found" everywhere) and with existing accounts.
> "Found" only means that a profile with that name exists, not that it belongs to the same person.
>
> Some big sites (Reddit, Facebook, LinkedIn, Etsy, ...) are not included: they sit behind bot protection
> (Cloudflare/Akamai) that recognises scripts by more than just the User-Agent.

**Username variants.** Often you only know a real name. "Jan Peeters" becomes `janpeeters`, `jan.peeters`,
`jpeeters`, `peetersj`, ... and Dutch/Flemish name particles are handled ("Zoë Van den Broeck" → `zoevandenbroeck`,
but also `zoebroeck`). One click on a variant starts the search.

**Report.** After a search, *report .md* downloads a Markdown report with all found profiles per category, what
couldn't be checked, and a reminder that "found" still needs manual verification.

### GitHub OSINT
![GitHub OSINT](docs/screenshots/github.png)

- **Emails from commits:** git writes the author's name and email into every commit. The tool reads the commits of
  the user's most recently pushed repositories and lists every address (GitHub's private `noreply` addresses are marked).
- **The real timezone:** the GitHub API shows commit times in UTC, but the `.patch` of a commit still contains the
  original `Date: ... -0700` line from the author's computer. The tool reads only the first few KB of the 6 most
  recent patches.
- **Activity pattern:** public events + commit times per hour (UTC) and per weekday. The quietest 6 hours are assumed
  to be the night (01:00-07:00 local time), which gives an estimated timezone. Tested on a well-known developer whose
  profile says "San Francisco Bay Area": git gave UTC-07:00/-08:00 (Pacific time), the activity estimate UTC-06:00.
- Without a token GitHub allows 60 API requests per hour (~8 lookups). A free `GITHUB_TOKEN` (no scopes) raises that
  to 5000.

### Account check (email → services)
![Account check](docs/screenshots/accounts.png)

Many websites reveal whether an email address has an account: the sign-up form says *"this email is already in use"*,
or the first login step shows the login methods of an existing account. This tool uses only such **silent** checks
(Spotify sign-up validation, WordPress.com login options, Adobe login step) plus the public **Gravatar** profile,
which can contain a name, employer, location and linked X/LinkedIn/GitHub/Instagram accounts.

Many OSINT tools abuse *"forgot password"* forms for this. That sends a reset email to the owner (they notice someone
is looking) and misuses the website, so it is deliberately not used. Each check was validated with a made-up address
(not registered everywhere) and a common one (registered everywhere). The lesson for website builders: always answer
"if an account exists, you'll get an email", whatever the address.

### Discord OSINT
![Discord OSINT](docs/screenshots/discord.png)

Uses only Discord's **public** endpoints, no bot and no login:
- **Discord ID → creation date:** every Discord ID (user, server or message) is a "snowflake" whose top bits encode
  the exact creation time. The tool decodes it with pure math, no request needed.
- **Invite link → server:** an invite (`discord.gg/python` or a code) reveals the server name, member and online
  counts, boost level, verification level, vanity URL and which channel the invite points to.
- **Server widget:** if an admin enabled the public widget, the tool lists the channels and the members who are
  online right now.

Reading an arbitrary user's profile, their servers or message history needs a bot inside that server, so it is
deliberately not built.

### Breach demo
![Breach demo](docs/screenshots/breach-demo.png)

A teaching page for presentations. It shows the **anatomy** of leaked data - a combolist line (`email:password`) and
a full **stealer log** (saved logins, autofill, cookies, crypto wallets) - so an audience understands what a breach
really exposes. Every record is **fictional and generated in code** (reserved `example.*` domains, made-up
passwords); no real breach data is used and no real person is exposed. Passwords are masked by default, with a
"reveal" button for the live moment. For checking a *real* email or password safely, the Email breach and Password
breach tools are the right ones.

This is a deliberate line: the dashboard never looks up the real passwords behind an email. That is what commercial
grey-market sites do; their source is stolen credential dumps and such a tool works against anyone. The demo teaches
the same lesson without any of that.

### Email headers
![Email headers](docs/screenshots/headers.png)

Paste the raw headers of a suspicious email (in Gmail: ⋮ → *Show original*). Fully offline, the tool reconstructs the
**delivery path** from the `Received:` hops, finds the **originating IP**, reads the **SPF/DKIM/DMARC** results from
`Authentication-Results`, and raises **spoofing signals** - for example a `Return-Path` or `Reply-To` that differs
from the `From`, or SPF/DMARC that did not pass. The IP parser is strict about octets so timestamps are never mistaken
for an address.

### TLS certificate
Connects to a domain over HTTPS and reads its certificate: issuer, validity, days left, TLS version, cipher and every
hostname it covers (the **SANs**). One certificate often serves many domains, and each SAN is a new lead - click it to
open Domain recon.

### URL unshortener
Expands a shortened link (bit.ly, t.co, ...) by following the redirects **one hop at a time without loading the final
page**, and shows the whole chain with the status code of each step. Useful to see where a suspicious link really goes
before clicking it.

### MAC lookup
The first half of a MAC address (the OUI) identifies the manufacturer, via macvendors.com. The tool also reads the two
special bits offline: whether the address is **locally administered** (randomised - common on modern phones for Wi-Fi
privacy, so it reveals no real vendor) and whether it is unicast or multicast.

### Photo geolocation
![Photo geolocation](docs/screenshots/geo.png)

Verification, not discovery: once you think you know where and when a photo was taken, this confirms or disproves it.
From a latitude, longitude, date and time it computes the **sun** (sunrise, sunset, solar noon, and the sun's altitude
and azimuth at that moment, which tells you the direction and length of shadows) with offline astronomy, and the
**historical weather** for that day from Open-Meteo's free archive (was it raining, as the photo shows?). Validated
against the solstices (Leuven, 21 June: sunrise 03:28 UTC, noon altitude 62.6°). Read the coordinates and date
straight from the Metadata extractor.

### Metadata extractor
![Metadata](docs/screenshots/metadata.png)

- **Images** (jpg/png/webp and **HEIC**, the default iPhone format, via `pillow-heif`): EXIF (camera, software,
  date), PNG text fields and ICC/XMP.
- **Videos** (MP4/MOV from Android and iPhone): the file is read box by box ("atoms"); the `mvhd` box gives the
  recording date and duration.
- **PDF:** Document Info (author, producer, dates) and XMP.
- **docx:** a docx is a zip file; the metadata lives in `docProps/core.xml`, `app.xml` and `custom.xml`.

**GPS location.** The tool looks in three places:
1. **EXIF GPS** (photos): degrees/minutes/seconds are converted to decimal degrees, plus altitude, GPS time,
   camera direction and speed when present.
2. **XMP** (fallback for photos that store GPS there, e.g. `exif:GPSLatitude="50,52.788N"`).
3. **ISO 6709** in videos: Android writes it in a `©xyz` box, iPhones in `com.apple.quicktime.location.ISO6709`,
   both as text such as `+50.8798+004.7005/`.

The coordinates are shown on a Leaflet/OpenStreetMap map, with links to Google Maps and Street View, and converted to
an **address** with OpenStreetMap's free Nominatim service (max 1 request per second, as its usage policy asks).
`0,0` ("Null Island") is ignored, because that's a broken GPS fix, not a real place. When there is no GPS, the page
explains the usual reasons: location turned off, or the file went through WhatsApp/Instagram/Facebook/..., which strip
metadata on upload.

**Clean version:** the image is re-saved without metadata (orientation is preserved; HEIC becomes JPEG), the PDF is
rewritten without info/XMP, and the property files inside the docx are emptied. Videos can be analysed but not cleaned.

**Security:** the tool checks the size (max 10 MB, videos 100 MB), the extension and the *magic bytes* (the content
must match the extension). There is a pixel limit against decompression bombs and a size check on zip entries.

### Domain recon
![Domain recon](docs/screenshots/domain.png)

- **WHOIS via RDAP**: the modern JSON successor of WHOIS. If a TLD (such as `.be`) has no RDAP, the tool falls back to
  classic WHOIS over TCP port 43, using a socket, so without any shell command.
- **DNS** with `dnspython`. All record types are queried in parallel.
- **Subdomains via certificate transparency:** every public TLS certificate is logged, and crt.sh searches those logs.
  crt.sh is often slow or overloaded; the tool then retries once and only shows the error in that section.
- **Website:** the homepage is visited once (HTTPS first). The tool shows the title, server and technology hints
  (`Server`, `X-Powered-By`, `<meta name="generator">`), checks six security headers (HSTS, CSP, X-Frame-Options,
  X-Content-Type-Options, Referrer-Policy, Permissions-Policy) with a short explanation of each missing one, and shows
  `robots.txt` and `.well-known/security.txt`.
- **Favicon hash:** Shodan indexes web servers by the MurmurHash3 of their base64-encoded favicon
  (`http.favicon.hash`). The hash is computed with a small pure-Python murmur3 (`backend/murmur.py`, checked against
  the reference values), with links to search Shodan and FOFA for other servers with the same icon: this can reveal
  forgotten test servers or the real server behind a CDN.
- **Breaches of the domain:** was the website/company itself ever breached? (XposedOrNot) For example dropbox.com
  shows the 2012 breach of 68 million accounts.

![Domain recon - website](docs/screenshots/domain-web.png)

### IP lookup
![IP lookup](docs/screenshots/ip.png)

Works with IPv4, IPv6 or a hostname. A **reverse DNS** lookup (PTR record) gives the hostname of the IP.
Private addresses (192.168.x.x, ...) are recognised and never sent to an external API.

**Open ports** come from **Shodan InternetDB** (free, no key): Shodan scans the whole internet continuously, and this
tool only *reads* those results - it never scans anything itself. Risky services (RDP, SMB, databases, Redis, ...)
are highlighted. The CVE list is derived from the detected software versions, so it shows *possible* vulnerabilities,
not confirmed ones. Try `scanme.nmap.org`, the official test server of the Nmap project.

### ASN lookup
An ASN (Autonomous System Number) is the "ID" of a network on the internet, e.g. AS13335 = Cloudflare. Enter an ASN,
an IP address or an organisation name ("telenet") and the tool shows the owner, every announced IPv4/IPv6 range, the
number of IPv4 addresses and the upstream providers it buys transit from. Clicking a range opens it in IP lookup.
Source: the RIPEstat Data API (free, no key).

### Email check
Checks the format (lengths according to RFC 5321), the MX records (including "null MX" and the fallback to the
A record) and a list of disposable domains (`backend/data/disposable_domains.txt`). **No** email is sent.

### Email breach
![Email breach](docs/screenshots/breach.png)

Looks up which known data breaches an email address appears in, using the free **XposedOrNot** database (no API key).
For every breach it shows the name, year, number of records, industry, a description, which data types leaked, and how
the passwords were stored (plaintext / hashed). It also aggregates an overall risk score and every unique data type.

It deliberately **never returns the actual passwords**. The only sources for plaintext passwords are stolen credential
dumps, and a "look up the password for this email" tool would work for anyone's address, not just your own — so that is
not built. Use this tool to see *where* to change your password, and the Password breach tool to test a specific one.

### Password breach check (k-anonymity)
![Password](docs/screenshots/password.png)

1. The password is hashed with SHA-1, e.g. `CBFDAC6008F9CAB4083784CBD1874F76618D2A97`.
2. Only the **first 5 characters** (`CBFDA`) are sent to `api.pwnedpasswords.com/range/CBFDA`.
3. HIBP returns about 2000 hash suffixes that start with those 5 characters.
4. The comparison happens **locally**.

So HIBP never sees the password or the full hash, and cannot know which of the ~2000 candidates you were looking for.
With the `Add-Padding` header fake results are added as well, so even the size of the response reveals nothing.
The password is sent via POST (never in a URL) and is never stored.

### Phone info
![Phone](docs/screenshots/phone.png)

Uses `phonenumbers`, the Python port of Google's libphonenumber. It works completely offline. Note: the "carrier" is
the original operator. Because of number portability, the number may have moved to another operator since.

### Wayback lookup
![Wayback](docs/screenshots/wayback.png)

Uses the archive.org CDX API with `collapse=timestamp:8` (at most one snapshot per day). You get the very first
snapshot and the 100 most recent ones, filterable by year.

### Dork generator
![Dork generator](docs/screenshots/dorks.png)

Builds ready-made search engine queries ("Google dorks") for a target. The type is detected automatically:
- **Domain:** indexed subdomains, documents, config/backup/log files, open directory listings, login pages, error
  messages, employee emails, mentions on paste sites and GitHub.
- **Email:** exact mentions, paste sites, code, documents, social media.
- **Name / username:** LinkedIn, X, Instagram, Reddit, GitHub, documents, profile pages.
- **Phone:** the number in all its written forms (+32 470..., 0470 ..., 32470...), ads, documents.

Every query has a copy button and links for Google, Bing and DuckDuckGo. The tool itself makes **no requests at all**:
it only builds links, you decide what to open. Quotes in the input are removed so they can't break out of the query.

### Reverse image
![Reverse image](docs/screenshots/reverse-image.png)

Two modes. **By URL:** paste an image link and get one-click search links for Google Lens, Bing Visual Search,
Yandex, TinEye and SauceNAO. **By upload:** drop a profile photo; the tool shows a local preview, opens each engine's
"search by image" page (where you drop the same file - the tool never uploads the photo), and pulls the **GPS
location and camera/EXIF clues** out of the file with the metadata tool. TinEye can sort by *oldest* (original
source); Yandex is usually strongest for faces and places. **Face search engines such as PimEyes are deliberately
left out**: finding every photo of a person's face is a stalking tool, not OSINT practice.

### PFP cross-check
![PFP cross-check](docs/screenshots/pfp.png)

Answers "which platforms use this same profile picture?". You give a username and (optionally) a reference photo -
for example an Instagram profile picture you saved. The tool fetches the **public avatar** for that username on
GitHub, GitLab, Bluesky, Mastodon, Chess.com and Scratch, and compares each one to the reference with a **perceptual
hash** (dHash): a 64-bit fingerprint that survives resizing and recompression, so the *same* picture matches even at
a different size. A difference of 0-8 bits is "same picture", 9-16 "similar", more is "different". Without a reference
photo it instead groups the platforms that share the same avatar with each other.

Same avatar + same username on another platform is strong evidence it is the same person. It matches the **exact
image, not the face**, so it is reverse-image matching, not face recognition. Instagram, TikTok and Facebook hide
their avatars behind a login, so they can't be fetched - you bring the picture in yourself.

### Crypto address
![Crypto address](docs/screenshots/crypto.png)

Blockchains are public ledgers: anyone can read every transaction ever made. For a Bitcoin address (`1...`, `3...`,
`bc1...`, via mempool.space) or an Ethereum address (`0x...`, via Blockscout) the tool shows the balance, its value in
EUR/USD (CoinGecko), the totals and the latest 25 transactions, including ENS names such as `vitalik.eth`.
Crypto is *pseudonymous*, not anonymous.

### History
![History](docs/screenshots/history.png)

---

## Project structure

```
OSINT-Dashboard/
├── start.bat                # Windows: start everything + open the browser
├── backend/
│   ├── main.py              # FastAPI app: routers, logging, error handling
│   ├── run.py               # entry point: ASCII banner + uvicorn
│   ├── config.py            # settings from .env
│   ├── net.py               # shared httpx client (User-Agent, timeouts, errors)
│   ├── validate.py          # input validation (domains, IPs)
│   ├── history.py           # SQLite history + endpoints
│   ├── terminal.py          # banner and coloured request log
│   ├── murmur.py            # MurmurHash3 for Shodan favicon hashes
│   ├── data/                # sites.json, disposable domains, database
│   ├── scripts/             # import_sites.py: import + validate sites from Sherlock/Maigret
│   └── tools/               # one module per tool, each with its own /api/<tool>
├── frontend/
│   ├── src/pages/           # one page per tool + Home + History
│   ├── src/components/      # sidebar, UI building blocks, map, export
│   └── nginx.conf           # production: static files + /api proxy
└── docker-compose.yml
```

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Status + loaded tools |
| GET | `/api/username/stream?username=` | SSE stream with results |
| POST | `/api/metadata` · `/api/metadata/clean` | Upload (multipart `file`) |
| GET | `/api/domain?domain=` | WHOIS + DNS + subdomains |
| GET | `/api/ip?ip=` | IP or hostname |
| GET | `/api/email?email=` | Email check |
| GET | `/api/breach?email=` | Which breaches an email is in |
| POST | `/api/password` | `{"password": "..."}` |
| GET | `/api/phone?number=&region=BE` | Number info |
| GET | `/api/wayback?url=` | Snapshots |
| GET | `/api/dorks?target=&kind=auto` | Search engine dorks |
| GET | `/api/username/permutations?name=` | Username variants from a real name |
| GET | `/api/github?username=` | GitHub OSINT |
| GET | `/api/accounts?email=` | Services an email is registered on |
| GET | `/api/asn?query=` | ASN, IP ranges and upstreams |
| GET | `/api/reverse-image?url=` | Reverse image search links |
| POST | `/api/pfp` | Profile-picture cross-check (multipart) |
| POST | `/api/headers` | Email header analysis |
| GET | `/api/tls?domain=` | TLS certificate |
| GET | `/api/unshorten?url=` | Redirect chain |
| GET | `/api/mac?mac=` | MAC vendor |
| GET | `/api/geo?lat=&lon=&date=&time=` | Sun + weather |
| GET | `/api/crypto?address=` | Bitcoin / Ethereum address |
| GET | `/api/discord?query=` | Discord ID, invite or server widget |
| GET | `/api/breach-demo?reveal=` | Fictional breach sample data |
| GET/POST/PATCH/DELETE | `/api/board/...` | Investigation board (cases, cards, connections) |
| GET / DELETE | `/api/history` · `/api/history/{id}` | History |

## Tests & CI

The backend has an offline test suite (`backend/tests/`, run with `cd backend && python -m pytest tests`) covering the
pure logic: input validation, the murmur3 favicon hash, username variants, the perceptual hash, the sun math, email
header spoofing detection, the investigation board (CRUD + cascade), the breach demo and more. A GitHub Actions
workflow (`.github/workflows/ci.yml`) runs those tests and builds the frontend on every push and pull request.

See [RESOURCES.md](RESOURCES.md) for a curated list of OSINT tools (legitimate, open source and grey-market) and the
ethical line this project holds.

## Optional password lock

By default the dashboard needs no login. Set `DASHBOARD_PASSWORD` in `.env` and the whole thing is locked behind a
simple shared-password screen - useful when you expose it on a home server. The backend then rejects API calls without
a valid session cookie (except the health check), and the frontend shows an unlock screen. It is a single shared
password, not a full user system.

## Security in short
- Input validation on every endpoint (regex, length limits, `ipaddress`, IDN → punycode).
- No shell commands: WHOIS goes through a socket and DNS through `dnspython`, so no command injection.
- SQL with parameters (`?`), so no SQL injection.
- Uploads are limited in size and type and checked for magic bytes, with protection against decompression bombs.
- Clear User-Agent, timeouts, a concurrency limit and a rate limit on outgoing requests.
- In Docker the backend runs as a non-root user and is only reachable through nginx.
