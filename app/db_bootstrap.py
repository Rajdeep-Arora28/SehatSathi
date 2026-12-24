"""One time operator task for the AWS stack. Never prints credentials."""
import os
import secrets

import psycopg
from psycopg import sql


def main():
    if os.getenv("SEHATSAATHI_DB_USER") != "sehat_app":
        raise RuntimeError("Unexpected application role name.")
    with psycopg.connect(host=os.environ["SEHATSAATHI_DB_HOST"], dbname="sehatsaathi",
                         user=os.environ["ADMIN_DB_USER"], password=os.environ["ADMIN_DB_PASSWORD"],
                         sslmode="require", connect_timeout=15) as db:
        exists = db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", ("sehat_app",)).fetchone()
        if not exists:
            db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier("sehat_app"), sql.Literal(os.environ["SEHATSAATHI_DB_PASSWORD"])))
        db.execute("GRANT CONNECT ON DATABASE sehatsaathi TO sehat_app")
        db.execute("GRANT USAGE, CREATE ON SCHEMA public TO sehat_app")
    print("Database role is ready. Existing role passwords are not changed.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Database bootstrap failed. Check task configuration and database access.", flush=True)
        raise SystemExit(1)
