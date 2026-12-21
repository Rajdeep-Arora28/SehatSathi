# SehatSathi

SehatSathi helps families review hospital bill line items and organise health insurance claim preparation. It is a document assistance tool, not a medical, insurance, legal, or financial decision maker.

## Current slice

- FastAPI service with a health endpoint
- Streamlit landing page with explicit product boundaries
- Docker-ready local setup

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Start the API: `uvicorn app.api:app --reload --port 8000`
4. In another terminal, run the UI: `streamlit run app/ui.py`
5. Check API status at `http://localhost:8000/health`.

No real bills or policy documents should be used in development. Synthetic examples only.
