"""Build a PostgreSQL connection URL from injected secrets without logging it."""
import os
from urllib.parse import quote


def database_url():
    url = os.getenv("DATABASE_URL", "").strip()
    if url:
        return url
    host = os.getenv("SEHATSAATHI_DB_HOST", "")
    user = os.getenv("SEHATSAATHI_DB_USER", "")
    password = os.getenv("SEHATSAATHI_DB_PASSWORD", "")
    name = os.getenv("SEHATSAATHI_DB_NAME", "sehatsaathi")
    if host and user and password:
        return f"postgresql://{quote(user, safe='')}:{quote(password, safe='')}@{host}:5432/{quote(name, safe='')}"
    return ""
