# SehatSathi

SehatSathi helps people organise hospital bills and insurance policy text, review bill lines, and find related policy clauses. It is an early-stage project: use synthetic records only. It helps organise documents; it does not diagnose, decide coverage, promise reimbursement, or submit claims.

## Start on Windows

1. Open PowerShell in the repository folder.
2. Run `powershell -ExecutionPolicy Bypass -File scripts/run-local.ps1`.
3. Open the UI at `http://localhost:8501`; API docs are at `http://localhost:8000/docs`.
4. Create a local account with a unique password or sign in.
5. On **Home** or **Documents**, click **Load example bill and policy** for a walkthrough, or add your own selectable-text files.
6. In **Bill review**, check the bill, correct lines, save your review, and read the policy references and checklist.
7. In **History and exports**, download the PDF or CSV and record feedback.

The local launcher creates `.venv` if needed, installs dependencies, starts both services, and stops the API job when the UI exits. For Linux/macOS, create a virtual environment, install `requirements.txt`, then run `uvicorn app.api:app --port 8000` and `streamlit run app/ui.py` in separate terminals.

## Docker

Run `docker compose up --build` from the repository root. Open Streamlit at `http://localhost:8501`; API docs are at `http://localhost:8000/docs`; process metrics are at `http://localhost:8000/metrics`. Docker runs the UI and API in separate non-root containers, and SQLite is stored in a named volume.

## Free public hosting

The public service is live at [sehatsaathi-demo.onrender.com](https://sehatsaathi-demo.onrender.com). It runs from the `main` branch and uses the Render Blueprint below.

The repo includes a Render Blueprint at `render.yaml`. It provisions a free Docker web service and a free Render PostgreSQL database in the same region, then injects the database's private connection string into `DATABASE_URL`. The service starts with `SEHATSAATHI_SYNTHETIC_ONLY=true`: custom uploads, free-text bill/policy inputs and feedback notes are disabled, and reviews can only save edits to bundled sample rows.

The existing Blueprint syncs future commits from `main`. It creates one free web service and one free Postgres database; do not choose an upgrade. The service startup checks database readiness before it launches the UI. After a code change, confirm the Render deploy is live and walk through the synthetic starter pack.

The free deployment is for a capstone walkthrough only. Render free web services sleep after 15 minutes idle and have an ephemeral filesystem. The free Render database has 1 GB storage, no backups, and expires after 30 days; export any records you want to preserve before expiry. Do not upgrade to a paid plan or use real health records. Review [Render's current free-instance limits](https://render.com/docs/free).

## Included features

- Local account registration/login, salted PBKDF2 password hashes, 12-hour sessions, logout, and account-scoped data.
- Session tokens are hashed before storage; invalid usernames take the same PBKDF2 path as password failures, and login-failure tracking has a memory cap.
- Account deletion with associated documents, analyses, feedback, and sessions removed.
- English and Hindi interface, a guided workflow, one-click example records, document search, totals by bill category, extracted-text preview, history, and feedback.
- TXT, Markdown, CSV, and selectable-text PDF upload, capped at 8 MB and 30 pages in local mode. Text is saved to local SQLite, or PostgreSQL when `DATABASE_URL` is set.
- Bill line parsing (`description | amount`), category tags, totals, uncertainty and repeated-line review flags.
- Policy clause retrieval with source page references and explicit human review. This is transparent keyword retrieval, not an LLM.
- Claim-readiness checklist, user-editable review, CSV/PDF report downloads, and feedback summaries.
- 50 synthetic category cases and 50 synthetic one-line parsing cases, plus API regression tests and GitHub Actions CI.
- Request ID logging, security headers, readiness checks, and dependency-free Prometheus-format process metrics.

## Data and security boundary

Use synthetic documents only. Local SQLite is not encrypted at rest. Local account controls are suitable for development, not a production health-data service. In public synthetic-only mode, custom documents and free-text entries are rejected by both UI and API. Session rate limiting and metrics are process-local; there is no independent security review or automated retention system. Do not upload real patient/insurance records.

Scanned-image OCR, semantic RAG/LLM, external insurer/Google integration, production identity, and production privacy controls are not implemented. The hosted Render service is live, but it is not a production health-data service. Keyword policy lookup can miss relevant clauses. Confirm the full policy and contact the insurer for decisions.

The repository has Dockerized local deployment, a free public hosting configuration, and CI checks, but it is not a production health-data service. The free-tier limits and exact production blockers are documented in [`docs/PRODUCTION_READINESS.md`](docs/PRODUCTION_READINESS.md).

The [SehatSathi project blueprint](docs/SehatSathi_Project_Blueprint.pdf) covers the product workflow, personalization roadmap, AI guardrails, evaluation plan, AWS gates, walkthrough script, and Codex/Claude work split.

## Checks

- `python evals/score_categories.py` - synthetic category fixture only.
- `python evals/score_bill_text.py` - synthetic single-line parsing fixture only.
- `python -m pytest -q` - API regression suite.
