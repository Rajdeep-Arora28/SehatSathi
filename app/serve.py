"""Run the public SehatSathi site and cookie API on a single port."""
import os
import sys

import uvicorn

from app.db_config import database_url


def main() -> int:
    if os.getenv("SEHATSAATHI_REQUIRE_POSTGRES", "false").casefold() in {"1", "true", "yes"} and not database_url():
        print("DATABASE_URL is required for this deployment; refusing ephemeral SQLite storage.", file=sys.stderr, flush=True)
        return 2
    os.environ.setdefault("SEHATSAATHI_WORKER_ENABLED", "false")
    os.environ.setdefault("SEHATSAATHI_SYNTHETIC_ONLY", "true")
    from app.site import site, DIST

    if not (DIST / "index.html").is_file():
        print("Run npm ci --prefix web and npm run build --prefix web before starting.", file=sys.stderr)
        return 2
    uvicorn.run(site, host=os.getenv("SEHATSAATHI_UI_BIND_ADDRESS", "127.0.0.1"),
                port=int(os.getenv("PORT", "8501")), access_log=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
