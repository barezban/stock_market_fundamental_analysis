# config/settings.py

import os
from dotenv import load_dotenv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE, override=False)

BRSAPI_KEY = os.getenv("BRSAPI_KEY")

CODAL_API_BASE_URL = (
    "https://api.brsapi.ir/Codal/v2/Announcement.php"
)

if not BRSAPI_KEY or BRSAPI_KEY == "YOUR_API_KEY":
    raise ValueError(
        "BRSAPI_KEY is not defined in environment variables."
    )

API_CONNECT_TIMEOUT = 10
API_READ_TIMEOUT = 30

DOWNLOAD_CONNECT_TIMEOUT = 10
DOWNLOAD_READ_TIMEOUT = 60

MAX_RETRIES = 3
RETRY_BACKOFF = 2

REQUEST_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "iran_stock_ai/1.0"
}