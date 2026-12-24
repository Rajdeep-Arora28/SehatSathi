# SehatSathi architecture (synthetic records)

```mermaid
flowchart LR
  Browser[Streamlit browser UI] --> UI[Streamlit server]
  UI --> API[FastAPI service]
  API --> Auth[PBKDF2 users and 12-hour opaque sessions]
  API --> Store[(SQLite locally / PostgreSQL when DATABASE_URL is set)]
  API --> Text[Selectable-text extractors]
  Text --> Bill[Deterministic bill parser]
  Text --> Policy[Keyword policy retrieval]
  API --> Review[Human review / corrections]
  Review --> Export[CSV and PDF exports]
  API --> Metrics[Request IDs, logs, process metrics]
```

## Runtime

Locally, Streamlit serves the UI on port 8501 and FastAPI serves the API/OpenAPI docs on port 8000. Docker Compose runs each in its own non-root container; the API owns the SQLite named volume and the UI calls it over the Compose network.

For the free public synthetic-only service, `render.yaml` provisions one Docker web service and a Render PostgreSQL database in the same region. `app.serve` binds Streamlit to Render's `PORT` and runs FastAPI on loopback port 8000. Render supplies the private PostgreSQL connection through `DATABASE_URL`. The backend is not directly exposed to the internet. The app creates required tables/indexes at startup.

With no `DATABASE_URL`, SQLite defaults to `data/sehatsaathi.sqlite3` and is ignored by Git. `SEHATSAATHI_DB_SSLMODE` defaults to `require` for PostgreSQL.

## Data flow

1. A user creates a local account or signs in. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes. Sessions use random bearer tokens, store only a SHA-256 token digest, and expire after 12 hours.
2. The UI uploads a small TXT/MD/CSV or selectable-text PDF in local mode. API enforces an 8 MB and 30-page cap and extracts text. Public synthetic mode rejects custom uploads.
3. Extracted text and metadata are saved under the authenticated username in SQLite locally or PostgreSQL when configured.
4. Bill items are parsed into structured rows. Exact repeated description/amount pairs become review flags.
5. Policy clauses are split with source page references and matched by transparent keyword overlap. No model is used.
6. The user edits rows, saves the corrections, then exports CSV or a PDF summary.
7. Feedback is stored for future iteration.
8. Request IDs, security headers, readiness checks, request duration metrics, and server error counters support local operations.

## Trust boundaries and limits

- This is a local learning project, not a production health-data service.
- SQLite is not encrypted at rest, and local auth has not had an independent security review.
- The free hosted service sets `SEHATSAATHI_SYNTHETIC_ONLY=true`, rejects custom upload/text/note inputs, and limits review edits to bundled sample rows. It still stores accounts and synthetic analyses.
- Never use real health/insurance documents in either mode.
- The hosted free tier has no production SLA or backup promise: Render web services sleep and have an ephemeral filesystem; the free Render PostgreSQL database expires after 30 days and has no backups.
- Scanned-page OCR, semantic retrieval, hosted auth, rate limits across multiple workers, durable audit logging, secret-rotation policies, backups, and retention automation are not yet implemented.
- PostgreSQL connectivity is implemented, but the free service has no automated schema migration process or separate restricted runtime database role.
- The `/metrics` endpoint and login-failure limiter are in-memory and process-local. They are useful for local diagnosis but do not coordinate across replicas.
- Retrieved clauses may be incomplete or irrelevant. The app must not infer approval, coverage, or payout.

