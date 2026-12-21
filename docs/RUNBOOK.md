# Local demo runbook

## Start

1. Activate `.venv`.
2. Terminal 1: `uvicorn app.api:app --reload --port 8000`.
3. Terminal 2: `streamlit run app/ui.py`.
4. Open `http://localhost:8501`; API docs are at `http://localhost:8000/docs`.
5. Upload both files in `data/synthetic/` and run analysis.

## Expected demo result

- The synthetic bill is parsed into six line items; the printed grand total is ignored as a line item.
- A repeated blood-test line is flagged for manual review.
- Some policy excerpts are retrieved and shown as potential matches, not coverage answers.
- CSV export contains the user-reviewed item rows.
- Analysis history and feedback are stored in local SQLite.

## Local data and reset

SQLite defaults to `data/sehatsaathi.sqlite3` and is git-ignored. The current UI's workspace header is a demo label, not real authentication. The database may contain uploaded text. Use only synthetic data. To reset a demo workspace, stop the API and remove the local database file through File Explorer or PowerShell; this does not delete Git-tracked source.

## Known failures / recovery

- API not reachable: confirm port 8000 and the API health endpoint.
- PDF has no selectable text: scanned-image OCR is not implemented; use a text PDF or synthetic TXT fixture.
- No policy match: inspect clause wording; keyword retrieval may miss relevant sections.
- Wrong category or duplicate flag: edit/ignore after checking the source; log feedback.
- Database lock: stop duplicate API processes, then restart.

## Production gaps

Replace demo identity with a verified auth provider, isolate/ encrypt stored data, add retention/deletion policy and audit controls, run a security review, and obtain appropriate service/privacy review before any real sensitive document use. Add OCR and broader evaluation before presenting document extraction as reliable.
