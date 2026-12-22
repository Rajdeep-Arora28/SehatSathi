# SehatSathi

SehatSathi is a local end-to-end synthetic-data prototype for reviewing hospital bill items and finding relevant text in an insurance policy. It helps organise documents; it does not diagnose, decide coverage, promise reimbursement, or submit claims.

## Start on Windows

1. Open PowerShell in the repository folder.
2. Run `powershell -ExecutionPolicy Bypass -File scripts/run-local.ps1`.
3. Open the UI at `http://localhost:8501`; API docs are at `http://localhost:8000/docs`.
4. Create a local account with a unique password or sign in.
5. In **My workspace**, upload `data/synthetic/sample_policy.txt` as a policy and `data/synthetic/sample_bill.txt` as a bill.
6. In **Analyze bill**, run analysis, review/edit rows, save corrections, inspect source pages and checklist, then export CSV/PDF.
7. In **History and feedback**, inspect saved reports and record feedback.

The local launcher creates `.venv` if needed, installs dependencies, starts both services, and stops the API job when the UI exits. For Linux/macOS, create a virtual environment, install `requirements.txt`, then run `uvicorn app.api:app --port 8000` and `streamlit run app/ui.py` in separate terminals.

## Docker

Run `docker compose up --build` from the repository root. Open Streamlit at `http://localhost:8501`; API docs are at `http://localhost:8000/docs`. SQLite is stored in a named Docker volume.

## Included features

- Local account registration/login, salted PBKDF2 password hashes, 12-hour sessions, logout, and account-scoped data.
- Account deletion with associated documents, analyses, feedback, and sessions removed.
- English/Hindi key UI labels, workspace counts, upload, extracted-text preview, history, and feedback.
- TXT, Markdown, CSV, and selectable-text PDF upload, capped at 8 MB and 30 pages. Text is saved to local SQLite.
- Bill line parsing (`description | amount`), category tags, totals, uncertainty and repeated-line review flags.
- Policy clause retrieval with source page references and explicit human review. This is transparent keyword retrieval, not an LLM.
- Claim-readiness checklist, user-editable review, CSV/PDF report downloads, and feedback summaries.
- 50 synthetic category cases and 50 synthetic one-line parsing cases, plus API regression tests and GitHub Actions CI.

## Data and security boundary

Use synthetic documents only. Local account controls are suitable for a private development demo, not a public or production deployment. SQLite is not encrypted at rest; session rate limiting is process-local; there is no independent security review, backup, or automated retention system. Do not expose this service to the public internet or use real patient/insurance records.

Scanned-image OCR, semantic RAG/LLM, external insurer/Google integration, production identity, cloud deployment, and production privacy controls are not implemented. Keyword policy lookup can miss relevant clauses. Confirm the full policy and contact the insurer for decisions.

## Checks

- `python evals/score_categories.py` - synthetic category fixture only.
- `python evals/score_bill_text.py` - synthetic single-line parsing fixture only.
- `pytest -q` - API regression suite.
