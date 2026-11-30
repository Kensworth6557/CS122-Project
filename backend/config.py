"""API keys, read from the environment or from backend/.env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# utf-8-sig also accepts files saved with a byte order mark (common on Windows).
load_dotenv(Path(__file__).with_name(".env"), encoding="utf-8-sig")


class ConfigError(RuntimeError):
    pass


def get_key(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(
            f"{name} is not set. Copy backend/.env.example to backend/.env "
            "and fill in the key."
        )
    return value
