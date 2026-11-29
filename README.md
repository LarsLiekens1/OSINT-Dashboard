# OSINT Dashboard

```
  ____  _____ _____ _   _ _______
 / __ \/ ____|_   _| \ | |__   __|
| |  | | (___   | | |  \| |  | |
| |  | |\___ \  | | | . ` |  | |
| |__| |____) |_| |_| |\  |  | |
 \____/|_____/|_____|_| \_|  |_|   D A S H B O A R D
```

A self-built **OSINT dashboard**: one web application with ten OSINT tools, each on its own page.
I wrote all the tools myself, inspired by well-known tools such as Sherlock and exiftool.

**Stack:** Python 3.12 · FastAPI · httpx (async) · SQLite · React · Vite · Tailwind · Leaflet · Docker

![Home](docs/screenshots/home.png)

> **Disclaimer:** only use these tools for your own research, with the consent of the person involved, or for
> educational purposes. Respect privacy, the law and the terms of service of the services you query.

---

## Features

| Tool | What it does | Source (free) |
|---|---|---|
| **Username search** | Searches a username on 470 validated sites (incl. Instagram, TikTok, X, YouTube, Twitch, Threads, Pinterest, Mastodon, GitHub), with live results via SSE | The sites themselves; list partly imported from Sherlock & Maigret |
| **Metadata extractor** | Metadata and GPS location (with address and map) from photos incl. iPhone HEIC, videos (MP4/MOV), PDF and docx, plus downloading a cleaned version | Local (Pillow, pillow-heif, pypdf) + OpenStreetMap for the address |
| **Domain recon** | WHOIS, DNS records (A, AAAA, MX, TXT, NS, CNAME, SOA), subdomains, website security headers, robots.txt and security.txt | RDAP / WHOIS, DNS, crt.sh, the website |
| **IP lookup** | Geolocation, ASN/ISP, proxy and hosting detection, reverse DNS, map | ip-api.com (or ipinfo.io with a token) |
| **Email check** | Format, MX records, disposable domain, free provider, role address | DNS + local list |
| **Email breach** | Which known data breaches an email appears in, when, and what data leaked (never the passwords) | XposedOrNot |
| **Password breach** | Checks whether a password has been leaked, using k-anonymity | Have I Been Pwned |
| **Phone info** | Country, type, original carrier, validity, timezone, formats | Local (phonenumbers) |
| **Wayback lookup** | First snapshot and the 100 most recent snapshots of a URL | Wayback Machine (CDX API) |
| **Dork generator** | Ready-made Google/Bing/DuckDuckGo queries for a domain, email, name or phone number | None (only builds links) |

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
  |  Tools    10 loaded                   |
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
| `CORS_ORIGINS` | `http://localhost:5173` | Frontends allowed to call the API |

---

## How each tool works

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

![Domain recon - website](docs/screenshots/domain-web.png)

### IP lookup
![IP lookup](docs/screenshots/ip.png)

Works with IPv4, IPv6 or a hostname. A **reverse DNS** lookup (PTR record) gives the hostname of the IP.
Private addresses (192.168.x.x, ...) are recognised and never sent to an external API.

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
| GET / DELETE | `/api/history` · `/api/history/{id}` | History |

## Security in short
- Input validation on every endpoint (regex, length limits, `ipaddress`, IDN → punycode).
- No shell commands: WHOIS goes through a socket and DNS through `dnspython`, so no command injection.
- SQL with parameters (`?`), so no SQL injection.
- Uploads are limited in size and type and checked for magic bytes, with protection against decompression bombs.
- Clear User-Agent, timeouts, a concurrency limit and a rate limit on outgoing requests.
- In Docker the backend runs as a non-root user and is only reachable through nginx.
