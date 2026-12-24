"""Additive schema migrations shared by SQLite and PostgreSQL.

Run inside one transaction. Existing records are never rewritten by a migration.
"""

MIGRATIONS = {
    1: (
        """CREATE TABLE IF NOT EXISTS claims (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            claim_type TEXT NOT NULL, status TEXT NOT NULL, bill_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
            policy_id TEXT REFERENCES documents(id) ON DELETE SET NULL, notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS claim_items (
            id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
            label TEXT NOT NULL, source TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0,
            position INTEGER NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS claims_owner_updated ON claims(owner, updated_at DESC)",
        "CREATE INDEX IF NOT EXISTS claim_items_claim_position ON claim_items(claim_id, position)",
        """CREATE TABLE IF NOT EXISTS preferences (
            owner TEXT PRIMARY KEY REFERENCES users(username) ON DELETE CASCADE,
            language TEXT NOT NULL DEFAULT 'English')""",
    ),
}


def migrate(db, *, postgres: bool) -> None:
    if postgres:
        # Serialize startup migrations across API replicas in the same database.
        db.execute("SELECT pg_advisory_xact_lock(817204193)")
    else:
        db.execute("BEGIN IMMEDIATE")
    db.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    from datetime import datetime, timezone

    applied = {row["version"] for row in db.execute("SELECT version FROM schema_migrations").fetchall()}
    for version, statements in sorted(MIGRATIONS.items()):
        if version in applied:
            continue
        for statement in statements:
            db.execute(statement)
        db.execute("INSERT INTO schema_migrations(version, applied_at) VALUES(?,?)",
                   (version, datetime.now(timezone.utc).isoformat()))
