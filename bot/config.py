"""Settings. Secrets come only from the environment (the server's .env), never from the repo."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
WEBAPP_DIR = ROOT / "webapp"

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-6")
ADMIN_CODE = os.getenv("ADMIN_CODE", "")
ADMIN_ID = int(os.getenv("ADMIN_ID") or 0)
PUBLIC_URL = os.getenv("PUBLIC_URL", "").rstrip("/")
# Only this line changes when the site moves from /test to its final address.
SITE_URL = os.getenv("SITE_URL", "https://globalcolorist.klymazone.com/test").rstrip("/")
PORT = int(os.getenv("PORT", "8090"))

AI_PER_USER_DAY = int(os.getenv("AI_PER_USER_DAY", "30"))
AI_TOTAL_DAY = int(os.getenv("AI_TOTAL_DAY", "1000"))

LANGS = ("ru", "uk", "en", "pl")
