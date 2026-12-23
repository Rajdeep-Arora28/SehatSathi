# Local demo runbook

## Start and use

On Windows, run `powershell -ExecutionPolicy Bypass -File scripts/run-local.ps1`. On other systems, activate a Python virtual environment, install `requirements.txt`, then start Uvicorn on port 8000 and Streamlit on port 8501 in separate terminals.

Open `http://localhost:8501`, create a local account, and click **Load synthetic starter pack**. Analyze the sample bill, inspect the extracted text and policy references, edit and save line items, then download CSV/PDF and record feedback.

## Free public synthetic demo

`render.yaml` defines a single free Docker web service. Set `DATABASE_URL` from a Supabase **Session pooler** connection string on port 5432 in Render's secret prompt. Render starts `app.serve`, which keeps FastAPI private on loopback and exposes Streamlit on Render's `PORT`. Set `SEHATSAATHI_SYNTHETIC_ONLY=true`; the Blueprint already does this. Never put the database connection string in Git or this runbook.

After deploy, use the hosted demo only with synthetic sample rows. Custom uploads, free-text bill/policy endpoints, notes, and arbitrary text edits are blocked in both the UI and API. Supabase Free may pause after a week of low activity and does not include backups; Render free services sleep after 15 idle minutes and have ephemeral filesystems. This is a capstone preview, not a reliable production service.

## Expected sample output

- Six bill line items; the printed grand total is not parsed as a line item.
- The repeated blood-test line is flagged for review.
- Potential policy text is cited by source page and marked for human verification.
- Checklist entries distinguish mentioned items from items to check.
- The sample pack button can be clicked more than once without duplicating the starter documents.

## Local data and reset

SQLite defaults to `data/sehatsaathi.sqlite3`, which is git-ignored. Accounts and uploaded text live in that file. Use synthetic data only. The UI supports account deletion; the database file can also be removed after stopping the app to reset the full local demo.

## Known failures / recovery

- Sign-in fails: check username/password and wait five minutes after repeated failed attempts.
- API unavailable: check port 8000 and `/health/ready`.
- PDF has no selectable text: scanned-image OCR is not implemented; use a text PDF or synthetic TXT fixture.
- No policy match: keyword retrieval may miss relevant sections; inspect the full source.
- Incorrect item/category: correct it in the review table and submit feedback.
- Docker is unavailable: use the local Python launcher.
- A Docker UI cannot reach the API: check that the Compose UI uses `http://api:8000` inside its network and that the API container is healthy.
- The UI reports an expired session: sign in again; sessions expire after 12 hours.

## Limits

The local SQLite demo has no encryption at rest, hosted identity, OCR, semantic RAG, or independent security review. When deployed, the Render/Supabase free preview is public but restricted to synthetic records and has free-tier reliability limits. The hosted instance is not live yet. Never use real health/insurance records.

## Health and observability

- API liveness: `GET /health`
- API readiness, including a database query: `GET /health/ready`
- Process-level Prometheus text metrics: `GET /metrics`
- Structured request-completion logs include request ID, method, path, status, and duration. No document body, username, token, or query parameter is logged.

The metrics and login-failure limiter are process-local. They reset when the API restarts and do not aggregate across replicas.
