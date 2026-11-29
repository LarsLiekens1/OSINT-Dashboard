# OSINT Dashboard

```
  ____  _____ _____ _   _ _______
 / __ \/ ____|_   _| \ | |__   __|
| |  | | (___   | | |  \| |  | |
| |  | |\___ \  | | | . ` |  | |
| |__| |____) |_| |_| |\  |  | |
 \____/|_____/|_____|_| \_|  |_|   D A S H B O A R D
```

Een zelfgebouwd **OSINT-dashboard**: één webapplicatie met acht OSINT-tools, elk met een eigen pagina.
Ik heb alle tools zelf geschreven, geïnspireerd op bekende tools zoals Sherlock en exiftool.

**Stack:** Python 3.12 · FastAPI · httpx (async) · SQLite · React · Vite · Tailwind · Leaflet · Docker

![Home](docs/screenshots/home.png)

> **Disclaimer:** gebruik deze tools alleen voor eigen onderzoek, met toestemming van de betrokkene of voor
> educatieve doeleinden. Respecteer privacy, de wet en de gebruiksvoorwaarden van de bevraagde diensten.

---

## Features

| Tool | Wat doet het? | Bron (gratis) |
|---|---|---|
| **Username search** | Zoekt een gebruikersnaam op 100 sites (o.a. Instagram, TikTok, X, YouTube, Twitch, Threads, Pinterest, Mastodon, GitHub), met live resultaten via SSE | De sites zelf (`backend/data/sites.json`) |
| **Metadata extractor** | EXIF/GPS uit foto's, metadata uit PDF en docx, plus download van een opgeschoonde versie | Lokaal (Pillow, pypdf) |
| **Domain recon** | WHOIS, DNS-records (A, AAAA, MX, TXT, NS, CNAME, SOA) en subdomeinen | RDAP / WHOIS, DNS, crt.sh |
| **IP lookup** | Geolocatie, ASN/ISP, proxy- en hostingdetectie, reverse DNS, kaart | ip-api.com (of ipinfo.io met token) |
| **Email check** | Formaat, MX-records, wegwerpdomein, gratis provider, rol-adres | DNS + lokale lijst |
| **Password breach** | Controleert of een wachtwoord gelekt is, met k-anonymity | Have I Been Pwned |
| **Phone info** | Land, type, oorspronkelijke provider, geldigheid, tijdzone, formaten | Lokaal (phonenumbers) |
| **Wayback lookup** | Eerste snapshot en de 100 recentste snapshots van een URL | Wayback Machine (CDX API) |

Daarnaast:
- **Zoekgeschiedenis** in SQLite: filteren, items verwijderen, alles wissen en opnieuw zoeken. Wachtwoorden worden nooit opgeslagen.
- **Export** van elk resultaat naar JSON of CSV, met bescherming tegen CSV-injectie.
- **Nette foutafhandeling** voor timeouts, rate limits en ongeldige input, met duidelijke Nederlandse meldingen.
- **Een rustige terminal:** een ASCII-banner bij het opstarten en één gekleurde logregel per request.

---

## Snel starten (Windows)

Dubbelklik **`start.bat`** in de projectmap. Het script:
1. maakt de eerste keer de Python-omgeving aan en installeert alle pakketten,
2. start de backend en de frontend elk in een eigen venster (de vensters "OSINT backend" en "OSINT frontend"),
3. wacht tot beide klaar zijn en opent http://localhost:5173 in je browser.

Stoppen doe je door de twee vensters te sluiten.

## Installatie (lokaal, handmatig)

Vereisten: **Python 3.12+** en **Node.js 20+**.

```bash
git clone https://github.com/LarsLiekens1/OSINT-Dashboard.git
cd OSINT-Dashboard
cp .env.example .env        # optioneel, alle waarden hebben defaults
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
  |  Tools    8 geladen                   |
  +---------------------------------------+

  TIJD      METHODE STATUS    DUUR  PAD
  ------------------------------------------------------------
  14:11:09  GET     200     2051ms  /api/username/stream
```

**Terminal 2: frontend**

```bash
cd frontend
npm install
npm run dev
```

Open daarna **http://localhost:5173**. De automatische API-documentatie (Swagger) staat op http://localhost:8000/docs.

## Installatie met Docker

```bash
docker compose up -d --build
```

Open daarna **http://localhost:8080**. De frontend (nginx) stuurt `/api` door naar de backend-container. De
backend is niet rechtstreeks bereikbaar van buitenaf en de geschiedenis staat in een Docker-volume (`osint-db`).
Logs bekijk je met `docker compose logs -f backend`.

## Configuratie (`.env`)

| Variabele | Default | Uitleg |
|---|---|---|
| `USER_AGENT` | `OSINT-Dashboard/1.0 (...)` | Duidelijke User-Agent voor alle uitgaande requests |
| `HTTP_TIMEOUT` | `10` | Timeout per request (seconden) |
| `USERNAME_CONCURRENCY` | `10` | Maximaal aantal gelijktijdige requests bij username search |
| `MAX_UPLOAD_MB` | `10` | Maximale uploadgrootte voor de metadata-tool |
| `IPINFO_TOKEN` | *(leeg)* | Optioneel: gebruik ipinfo.io (HTTPS) in plaats van ip-api.com |
| `CORS_ORIGINS` | `http://localhost:5173` | Frontends die de API mogen aanroepen |

Er is geen enkele betaalde API of verplichte key nodig.

---

## Uitleg per tool

### Username search
![Username search](docs/screenshots/username.png)

Elke site staat in `backend/data/sites.json` met een url-patroon en een detectiemethode:
- `status`: bestaat het profiel, dan is de statuscode 200, anders 404.
- `message`: er staat een bepaalde tekst op de pagina (`absent` = foutmelding, `present` = profieltekst).
  In die tekst wordt `{}` vervangen door de gebruikersnaam. Instagram en Threads geven bijvoorbeeld altijd HTTP 200
  terug, maar alleen bij een bestaand profiel staat `(@naam)` in de paginatitel.
- `redirect`: onbestaande profielen worden doorgestuurd naar een herkenbare URL.

Waar mogelijk gebruik ik een publieke API (`probe`) in plaats van de HTML-pagina, omdat die betrouwbaarder is.
Per site kun je ook extra `headers` meegeven (bv. een cookie om de YouTube-toestemmingspagina over te slaan).
Sites die een eerlijke User-Agent blokkeren (zoals Reddit, Facebook en LinkedIn) staan bewust niet in de lijst: we
doen ons niet voor als browser.
Alle requests lopen **async** via `httpx`, met een `asyncio.Semaphore` als concurrency-limiet. Elk resultaat gaat
meteen naar de browser via **Server-Sent Events**. Per client geldt bovendien een limiet van 5 zoekopdrachten per
minuut, zodat je de sites niet spamt.

> Ik heb de sitelijst gevalideerd met een verzonnen naam (overal "niet gevonden") en met bestaande accounts.
> "Gevonden" betekent alleen dat er een profiel met die naam bestaat, niet dat het dezelfde persoon is.

### Metadata extractor
![Metadata](docs/screenshots/metadata.png)

- **Afbeeldingen** (jpg/png/webp): EXIF (camera, software, datum), GPS omgezet naar decimale graden met een
  Leaflet/OpenStreetMap-kaart, PNG-tekstvelden en ICC/XMP.
- **PDF:** Document Info (auteur, producer, datums) en XMP.
- **docx:** een docx is een zip-bestand; de metadata staat in `docProps/core.xml`, `app.xml` en `custom.xml`.
- **Schone versie:** de afbeelding wordt opnieuw opgeslagen zonder metadata (oriëntatie blijft behouden), de PDF
  wordt herschreven zonder info/XMP, en in de docx worden de eigenschappenbestanden geleegd.

**Veiligheid:** de tool controleert de grootte (max 10 MB), de extensie en de *magic bytes* (de inhoud moet bij de
extensie passen). Er is een limiet op het aantal pixels tegen decompression bombs en een groottecheck op zip-onderdelen.

### Domain recon
![Domain recon](docs/screenshots/domain.png)

- **WHOIS via RDAP**: de moderne JSON-opvolger van WHOIS. Heeft een TLD (zoals `.be`) geen RDAP, dan valt de tool
  terug op klassieke WHOIS over TCP-poort 43, via een socket en dus zonder shell-commando.
- **DNS** met `dnspython`. Alle recordtypes worden parallel opgevraagd.
- **Subdomeinen via certificate transparency:** elk publiek TLS-certificaat wordt gelogd, en crt.sh doorzoekt die
  logs. crt.sh is vaak traag of overbelast; de tool probeert het dan één keer opnieuw en toont de fout alleen in dat
  onderdeel.

### IP lookup
![IP lookup](docs/screenshots/ip.png)

Werkt met IPv4, IPv6 of een hostnaam. Een **reverse DNS**-lookup (PTR-record) geeft de hostnaam van het IP.
Privé-adressen (192.168.x.x, ...) worden herkend en niet naar een externe API gestuurd.

### Email check
Controleert het formaat (lengtes volgens RFC 5321), de MX-records (inclusief "null MX" en de terugval op het
A-record) en een lijst met wegwerpdomeinen (`backend/data/disposable_domains.txt`). Er wordt **geen** mail verstuurd.

### Password breach check (k-anonymity)
![Password](docs/screenshots/password.png)

1. Het wachtwoord wordt gehasht met SHA-1, bv. `CBFDAC6008F9CAB4083784CBD1874F76618D2A97`.
2. Alleen de **eerste 5 tekens** (`CBFDA`) gaan naar `api.pwnedpasswords.com/range/CBFDA`.
3. HIBP stuurt ±2000 hash-suffixen terug die met die 5 tekens beginnen.
4. De vergelijking gebeurt **lokaal**.

HIBP ziet dus nooit het wachtwoord of de volledige hash, en kan niet weten welke van de ±2000 kandidaten je zocht.
Met de `Add-Padding`-header komen er ook nepresultaten bij, zodat zelfs de grootte van het antwoord niets verraadt.
Het wachtwoord gaat via POST (nooit in een URL) en wordt nergens opgeslagen.

### Phone info
![Phone](docs/screenshots/phone.png)

Gebruikt `phonenumbers`, de Python-port van Google's libphonenumber. Dat werkt volledig offline. Let op: de
"provider" is de oorspronkelijke operator. Door nummeroverdraagbaarheid kan het nummer intussen bij een andere
operator zitten.

### Wayback lookup
![Wayback](docs/screenshots/wayback.png)

Gebruikt de CDX API van archive.org met `collapse=timestamp:8` (maximaal één snapshot per dag). Je krijgt de eerste
snapshot ooit en de 100 recentste, te filteren per jaar.

### Geschiedenis
![Geschiedenis](docs/screenshots/history.png)

---

## Projectstructuur

```
OSINT-Dashboard/
├── backend/
│   ├── main.py              # FastAPI-app: routers, logging, foutafhandeling
│   ├── run.py               # startpunt: ASCII-banner + uvicorn
│   ├── config.py            # instellingen uit .env
│   ├── net.py               # gedeelde httpx-client (User-Agent, timeouts, fouten)
│   ├── validate.py          # inputvalidatie (domeinen, IP's)
│   ├── history.py           # SQLite-geschiedenis + endpoints
│   ├── terminal.py          # banner en gekleurde requestlog
│   ├── data/                # sites.json, wegwerpdomeinen, database
│   └── tools/               # één module per tool, elk met een eigen /api/<tool>
├── frontend/
│   ├── src/pages/           # één pagina per tool + Home + Geschiedenis
│   ├── src/components/      # Sidebar, UI-bouwstenen, kaart, export
│   └── nginx.conf           # productie: statische files + /api-proxy
└── docker-compose.yml
```

## API

| Methode | Endpoint | Omschrijving |
|---|---|---|
| GET | `/api/health` | Status + geladen tools |
| GET | `/api/username/stream?username=` | SSE-stream met resultaten |
| POST | `/api/metadata` · `/api/metadata/clean` | Upload (multipart `file`) |
| GET | `/api/domain?domain=` | WHOIS + DNS + subdomeinen |
| GET | `/api/ip?ip=` | IP of hostnaam |
| GET | `/api/email?email=` | E-mailcheck |
| POST | `/api/password` | `{"password": "..."}` |
| GET | `/api/phone?number=&region=BE` | Nummerinfo |
| GET | `/api/wayback?url=` | Snapshots |
| GET / DELETE | `/api/history` · `/api/history/{id}` | Geschiedenis |

## Beveiliging in het kort
- Inputvalidatie op elk endpoint (regex, lengtelimieten, `ipaddress`, IDN → punycode).
- Geen shell-commando's: WHOIS gaat via een socket en DNS via `dnspython`, dus geen command injection.
- SQL met parameters (`?`), dus geen SQL-injectie.
- Uploads worden beperkt in grootte en type en gecontroleerd op magic bytes, met bescherming tegen decompression bombs.
- Duidelijke User-Agent, timeouts, een concurrency-limiet en een rate limit op uitgaande requests.
- In Docker draait de backend als niet-root gebruiker en is hij alleen bereikbaar via nginx.
