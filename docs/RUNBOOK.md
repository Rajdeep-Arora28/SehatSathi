# Local demo runbook

## Start and use

On Windows, run `powershell -ExecutionPolicy Bypass -File scripts/run-local.ps1`. On other systems, activate a Python virtual environment, install `requirements.txt`, then start Uvicorn on port 8000 and Streamlit on port 8501 in separate terminals.

Open `http://localhost:8501`, create a local account, and upload `data/synthetic/sample_policy.txt` and `data/synthetic/sample_bill.txt`. Analyze the bill, inspect the extracted text and policy references, edit and save line items, then download CSV/PDF and record feedback.

## Expected sample output

- Six bill line items; the printed grand total is not parsed as a line item.
- The repeated blood-test line is flagged for review.
- Potential policy text is cited by source page and marked for human verification.
- Checklist entries distinguish mentioned items from items to check.

## Local data and reset

SQLite defaults to `data/sehatsaathi.sqlite3`, which is git-ignored. Accounts and uploaded text live in that file. Use synthetic data only. The UI supports account deletion; the database file can also be removed after stopping the app to reset the full local demo.

## Known failures / recovery

- Sign-in fails: check username/password and wait five minutes after repeated failed attempts.
- API unavailable: check port 8000 and `/health/ready`.
- PDF has no selectable text: scanned-image OCR is not implemented; use a text PDF or synthetic TXT fixture.
- No policy match: keyword retrieval may miss relevant sections; inspect the full source.
- Incorrect item/category: correct it in the review table and submit feedback.
- Docker is unavailable: use the local Python launcher.

## Limits

This local demo has no encryption at rest, hosted identity, cloud deployment, external integration, OCR, semantic RAG, or independent security review. Never expose it publicly or use real health/insurance records.
