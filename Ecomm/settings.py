import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
from .seed import LEVELS
LEVEL = os.environ.get("ECOMM_LEVEL", "everyday")
if LEVEL not in LEVELS:
    raise ValueError(f"ECOMM_LEVEL must be one of {LEVELS}")
DATABASE = Path(os.environ.get("ECOMM_DATABASE", str(BASE_DIR / "data" / f"{LEVEL}.sqlite3")))
