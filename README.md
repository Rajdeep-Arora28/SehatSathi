# SehatSathi

SehatSathi helps families review hospital bill line items and organise health insurance claim preparation. It is document assistance, not a medical, insurance, legal, or financial decision maker.

## Week 1 and 2 starter scope

- Bill text parsing with categories and possible repeated-item flags
- User-editable review table and CSV export
- Keyword policy clause lookup with page/section citations and an explicit human-review warning
- Discovery interview guide, architecture, and scope decision in `docs/`
- 50 generated synthetic category cases and a small baseline/current comparison in `evals/`
- Docker image recipe and GitHub Actions syntax/eval checks

**Evidence boundary:** no real customer discovery has been recorded. The 50-case set is synthetic and only evaluates category labels. The current policy search is keyword retrieval over supplied clauses, not semantic RAG or an LLM. There is no OCR, authentication, persistent storage, or cloud deployment yet.

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies: `python -m pip install -r requirements.txt`
3. Start the API: `uvicorn app.api:app --reload --port 8000`
4. In another terminal, start the UI: `streamlit run app/ui.py`
5. Open the UI and try the synthetic bill or policy example.
6. Run the synthetic eval: `python evals/score_categories.py`

Build the combined local container with `docker build -t sehatsaathi:dev .`; run it with `docker run --rm -p 8000:8000 -p 8501:8501 sehatsaathi:dev`.

Do not commit real bills, policy documents, credentials, or identifying health information. Use synthetic documents only in development.
