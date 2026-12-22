# SehatSathi architecture (local synthetic demo)

```mermaid
flowchart LR
  Browser[Streamlit browser UI] --> UI[Streamlit server]
  UI --> API[FastAPI service]
  API --> Auth[PBKDF2 users and 12-hour opaque sessions]
  API --> SQLite[(Local SQLite)]
  API --> Text[Selectable-text extractors]
  Text --> Bill[Deterministic bill parser]
  Text --> Policy[Keyword policy retrieval]
  API --> Review[Human review / corrections]
  Review --> Export[CSV and PDF exports]
```

## Runtime

Streamlit serves the UI on port 8501. FastAPI serves the API and OpenAPI docs on port 8000. Both run in one local Docker container for convenience, or in separate local processes. SQLite defaults to `data/sehatsaathi.sqlite3` and is ignored by Git.

## Data flow

1. A user creates a local account or signs in. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes. Sessions use random bearer tokens and expire after 12 hours.
2. The UI uploads a small TXT/MD/CSV or selectable-text PDF. API enforces an 8 MB and 30-page cap and extracts text.
3. Extracted text and metadata are saved under the authenticated username in SQLite.
4. Bill items are parsed into structured rows. Exact repeated description/amount pairs become review flags.
5. Policy clauses are split with source page references and matched by transparent keyword overlap. No model is used.
6. The user edits rows, saves the corrections, then exports CSV or a PDF summary.
7. Feedback is stored for future iteration.

## Trust boundaries and limits

- This is a local learning demo, not a production health-data service.
- SQLite is not encrypted at rest, and local auth has not had an independent security review.
- Do not expose the service to the public internet or use real health/insurance documents.
- Scanned-page OCR, semantic retrieval, hosted auth, rate limits across multiple workers, durable audit logging, cloud secrets, backups, and retention automation are not yet implemented.
- Retrieved clauses may be incomplete or irrelevant. The app must not infer approval, coverage, or payout.

