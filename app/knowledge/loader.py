import json
import functools
from pathlib import Path

from app.config import BASE_DIR


@functools.lru_cache(maxsize=1)
def load_products() -> dict:
    path = BASE_DIR / "knowledge" / "products.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=1)
def load_errors() -> dict:
    path = BASE_DIR / "knowledge" / "errors.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)
