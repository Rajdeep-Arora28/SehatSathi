# SehatSathi

SehatSathi helps families review hospital bill line items and organise health insurance claim preparation. It is a document assistance tool, not a medical, insurance, legal, or financial decision maker.

## Current workflow slice

- FastAPI health endpoint
- Deterministic parser for pasted `description | amount` rows
- Streamlit review table with editable rows and possible repeated-item flags
- Synthetic example only; no OCR or model is claimed yet

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Start the API: `uvicorn app.api:app --reload --port 8000`
4. In another terminal, run the UI: `streamlit run app/ui.py`
5. Click **Parse for review** in the UI. The sample bill is synthetic.
6. Check API status at `http://localhost:8000/health`.

The parser only reads text rows separated by a vertical bar. OCR, policy retrieval, authentication, persistence, and cloud deployment are not implemented yet. Do not use real bills or policy documents during development.
