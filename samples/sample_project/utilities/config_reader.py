"""Clean sample utility module."""

import os


def get_env_setting(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()
