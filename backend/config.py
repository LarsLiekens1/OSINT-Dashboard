# Centrale configuratie: alles komt uit .env (of omgevingsvariabelen), met veilige defaults.
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# .env staat in de root van het project; ontbreekt hij, dan gelden de defaults
load_dotenv(BASE_DIR.parent / ".env")

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# Duidelijke User-Agent: sites weten wie er aanklopt (netjes OSINT-gedrag)
USER_AGENT = os.getenv(
    "USER_AGENT",
    "OSINT-Dashboard/1.0 (educational portfolio project; +https://github.com/LarsLiekens1/OSINT-Dashboard)",
)

# Browser-User-Agent, alleen voor sites die bots blokkeren (gemarkeerd met "browser": true)
BROWSER_USER_AGENT = os.getenv(
    "BROWSER_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
)

# Timeouts en limieten voor uitgaande requests
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "10"))
USERNAME_CONCURRENCY = int(os.getenv("USERNAME_CONCURRENCY", "10"))

# Uploads (metadata-tool)
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))

# SQLite-database voor de zoekgeschiedenis
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "data" / "history.db"))

# Welke frontends de API mogen aanroepen (komma-gescheiden)
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# Optionele API keys (leeg = gratis bron zonder key)
IPINFO_TOKEN = os.getenv("IPINFO_TOKEN", "").strip()
