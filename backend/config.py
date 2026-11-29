# Central configuration: everything comes from .env (or environment variables), with safe defaults.
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# .env lives in the project root; if it's missing, the defaults apply
load_dotenv(BASE_DIR.parent / ".env")

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# Clear User-Agent: sites know who is knocking (good OSINT manners)
USER_AGENT = os.getenv(
    "USER_AGENT",
    "OSINT-Dashboard/1.0 (educational portfolio project; +https://github.com/LarsLiekens1/OSINT-Dashboard)",
)

# Browser User-Agent, only for sites that block bots (marked with "browser": true)
BROWSER_USER_AGENT = os.getenv(
    "BROWSER_USER_AGENT",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
)

# Timeouts and limits for outgoing requests
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "10"))
USERNAME_CONCURRENCY = int(os.getenv("USERNAME_CONCURRENCY", "25"))

# Uploads (metadata tool)
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
MAX_VIDEO_MB = int(os.getenv("MAX_VIDEO_MB", "100"))  # phone videos are much larger than photos

# SQLite database for the search history
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "data" / "history.db"))

# Which frontends may call the API (comma-separated)
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# Optional API keys (empty = free source without a key)
IPINFO_TOKEN = os.getenv("IPINFO_TOKEN", "").strip()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()  # free, raises the GitHub limit from 60 to 5000 requests/hour

# Optional: lock the dashboard behind a shared password (empty = no login required)
DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "").strip()
