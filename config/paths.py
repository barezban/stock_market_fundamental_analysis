# config/paths.py

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"

RAW_DATA_DIR = DATA_DIR / "raw"

CODAL_RAW_DIR = RAW_DATA_DIR / "codal"

LOG_DIR = PROJECT_ROOT / "logs"

for directory in [
    CODAL_RAW_DIR,
    LOG_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)