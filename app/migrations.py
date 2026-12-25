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
    2: (
        """CREATE TABLE IF NOT EXISTS document_assets (
            document_id TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
            owner TEXT NOT NULL, kind TEXT NOT NULL, sha256 TEXT NOT NULL,
            media_type TEXT NOT NULL, content_bytes BYTEA NOT NULL,
            UNIQUE(owner, kind, sha256))""",
        """CREATE TABLE IF NOT EXISTS document_jobs (
            document_id TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
            status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
            lease_until BIGINT NOT NULL DEFAULT 0, lease_token TEXT NOT NULL DEFAULT '', error_code TEXT NOT NULL DEFAULT '',
            facts_json TEXT NOT NULL DEFAULT '{}', updated_at TEXT NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS document_jobs_status ON document_jobs(status, lease_until)",
    ),
    3: (
        """CREATE TABLE IF NOT EXISTS policy_chunks (
            id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            page INTEGER NOT NULL, section TEXT NOT NULL, content TEXT NOT NULL,
            vector_json TEXT NOT NULL, source_hash TEXT NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS policy_chunks_document ON policy_chunks(document_id, page)",
        """CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role TEXT NOT NULL, content TEXT NOT NULL, metadata_json TEXT NOT NULL, created_at TEXT NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS messages_conversation ON messages(conversation_id, created_at)",
        """CREATE TABLE IF NOT EXISTS ai_usage (
            scope TEXT NOT NULL, day TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(scope, day))""",
    ),
    4: (
        """CREATE TABLE IF NOT EXISTS profiles (
            owner TEXT PRIMARY KEY REFERENCES users(username) ON DELETE CASCADE,
            display_name TEXT NOT NULL DEFAULT '', email TEXT, email_verified INTEGER NOT NULL DEFAULT 0)""",
        "CREATE UNIQUE INDEX IF NOT EXISTS profiles_email ON profiles(email) WHERE email IS NOT NULL",
        """CREATE TABLE IF NOT EXISTS family_members (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            name TEXT NOT NULL, relationship TEXT NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS family_owner ON family_members(owner)",
        """CREATE TABLE IF NOT EXISTS auth_codes (
            digest TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            purpose TEXT NOT NULL, address TEXT NOT NULL, expires_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS auth_limits (
            scope TEXT NOT NULL, bucket TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(scope,bucket))""",
    ),
    5: (
        """CREATE TABLE IF NOT EXISTS notification_reads (
            owner TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            notification_key TEXT NOT NULL, PRIMARY KEY(owner,notification_key))""",
    ),
    6: (
        """CREATE TABLE IF NOT EXISTS workspace_modes (
            owner TEXT PRIMARY KEY REFERENCES users(username) ON DELETE CASCADE, mode TEXT NOT NULL)""",
    ),
    7: (
        """CREATE TABLE IF NOT EXISTS document_family (
            document_id TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
            member_id TEXT NOT NULL REFERENCES family_members(id) ON DELETE CASCADE)""",
    ),
    8: (
        """CREATE TABLE IF NOT EXISTS policy_vectors (
            chunk_id TEXT NOT NULL REFERENCES policy_chunks(id) ON DELETE CASCADE,
            model_key TEXT NOT NULL, vector_json TEXT NOT NULL, PRIMARY KEY(chunk_id,model_key))""",
    ),
    9: (
        """CREATE TABLE IF NOT EXISTS audit_events (
            id TEXT PRIMARY KEY, owner TEXT REFERENCES users(username) ON DELETE SET NULL,
            action TEXT NOT NULL, status INTEGER NOT NULL, request_id TEXT NOT NULL, created_at TEXT NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS audit_owner_created ON audit_events(owner,created_at DESC)",
    ),
    10: (
        """CREATE TABLE IF NOT EXISTS browser_keys (
            owner TEXT PRIMARY KEY REFERENCES users(username) ON DELETE CASCADE,
            device_namespace TEXT NOT NULL UNIQUE, storage_key TEXT NOT NULL)""",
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
