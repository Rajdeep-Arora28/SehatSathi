# SehatSathi

SehatSathi is an end-to-end synthetic-data demo for reviewing hospital bill items and finding relevant text in an insurance policy. It helps organise documents; it does not diagnose, decide coverage, promise reimbursement, or submit claims.

## Start on Windows

1. Open PowerShell in the repository folder.
2. Run `powershell -ExecutionPolicy Bypass -File scripts/run-local.ps1`.
3. Open the UI at `http://localhost:8501`; API docs are at `http://localhost:8000/docs`.
4. Create a local account with a unique password or sign in.
5. In **My workspace**, click **Load synthetic starter pack** for a one-click walkthrough, or upload your own selectable-text files.
6. In **Analyze bill**, run analysis, review/edit rows, save corrections, inspect source pages and checklist, then export CSV/PDF.
7. In **History and feedback**, inspect saved reports and record feedback.

The local launcher creates `.venv` if needed, installs dependencies, starts both services, and stops the API job when the UI exits. For Linux/macOS, create a virtual environment, install `requirements.txt`, then run `uvicorn app.api:app --port 8000` and `streamlit run app/ui.py` in separate terminals.

## Docker

Run `docker compose up --build` from the repository root. Open Streamlit at `http://localhost:8501`; API docs are at `http://localhost:8000/docs`; process metrics are at `http://localhost:8000/metrics`. Docker runs the UI and API in separate non-root containers, and SQLite is stored in a named volume.

## Free public demo setup

The repo includes a Render Blueprint at `render.yaml`. It runs one Docker web service on Render's free tier and expects a Supabase PostgreSQL connection string in the secret `DATABASE_URL` setting. Use the Supabase **Session pooler** string on port `5432`; this works over IPv4 from Render. The service starts with `SEHATSAATHI_SYNTHETIC_ONLY=true`: custom uploads, free-text bill/policy inputs and feedback notes are disabled, and reviews can only save edits to bundled sample rows.

1. Create a free Supabase project and copy its Session pooler connection string from the Connect dialog.
2. Create a Render Blueprint from this public GitHub repository and enter the connection string into Render's secret prompt. Never commit it or paste it into chat.
3. Render builds the Docker image, creates the schema on startup and publishes an HTTPS `onrender.com` URL.
4. Confirm the service health check passes and complete the synthetic sample walkthrough.

The free deployment is for a capstone demo only. Render free services sleep after 15 minutes idle and have an ephemeral filesystem; Supabase Free can pause after a week of low database activity, has a 500 MB database limit, and does not include backups. Do not add a payment method or real health records. Review the providers' current limits in [Render's free-instance guide](https://render.com/docs/free), [Supabase's free-project pausing guide](https://supabase.com/docs/guides/platform/free-project-pausing), and [Supabase pricing](https://supabase.com/pricing).

## Included features

- Local account registration/login, salted PBKDF2 password hashes, 12-hour sessions, logout, and account-scoped data.
- Session tokens are hashed before storage; invalid usernames take the same PBKDF2 path as password failures, and login-failure tracking has a memory cap.
- Account deletion with associated documents, analyses, feedback, and sessions removed.
- English/Hindi key UI labels, a guided workflow, one-click synthetic demo setup, workspace search, bill category chart, extracted-text preview, history, and feedback.
- TXT, Markdown, CSV, and selectable-text PDF upload, capped at 8 MB and 30 pages in local mode. Text is saved to local SQLite, or PostgreSQL when `DATABASE_URL` is set.
- Bill line parsing (`description | amount`), category tags, totals, uncertainty and repeated-line review flags.
- Policy clause retrieval with source page references and explicit human review. This is transparent keyword retrieval, not an LLM.
- Claim-readiness checklist, user-editable review, CSV/PDF report downloads, and feedback summaries.
- 50 synthetic category cases and 50 synthetic one-line parsing cases, plus API regression tests and GitHub Actions CI.
- Request ID logging, security headers, readiness checks, and dependency-free Prometheus-format process metrics.

## Data and security boundary

Use synthetic documents only. Local SQLite is not encrypted at rest. Local account controls are suitable for a development demo, not a production health-data service. In public synthetic-only mode, custom documents and free-text entries are rejected by both UI and API. Session rate limiting and metrics are process-local; there is no independent security review or automated retention system. Do not upload real patient/insurance records.

Scanned-image OCR, semantic RAG/LLM, external insurer/Google integration, production identity, and production privacy controls are not implemented. A free Render/Supabase public-demo configuration is present, but no hosted deployment is live yet. Keyword policy lookup can miss relevant clauses. Confirm the full policy and contact the insurer for decisions.

The repository has Dockerized local deployment, a free public demo configuration, and CI checks, but it is not a production health-data service. The free-tier limits and exact production blockers are documented in [`docs/PRODUCTION_READINESS.md`](docs/PRODUCTION_READINESS.md).

The [SehatSathi project blueprint](docs/SehatSathi_Project_Blueprint.pdf) covers the product workflow, personalization roadmap, AI guardrails, evaluation plan, AWS gates, demo script, and Codex/Claude work split.

## Checks

- `python evals/score_categories.py` - synthetic category fixture only.
- `python evals/score_bill_text.py` - synthetic single-line parsing fixture only.
- `python -m pytest -q` - API regression suite.
