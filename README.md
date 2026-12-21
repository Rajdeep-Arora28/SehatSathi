# SehatSathi

SehatSathi is a local synthetic-data demo for reviewing hospital bill items and finding relevant text in a user-supplied insurance policy. It helps organise documents; it does not diagnose, decide coverage, promise reimbursement, or submit claims.

## Run the complete local demo

1. Use Python 3.12 or newer.
2. Create a virtual environment and install dependencies: `python -m venv .venv`, then `.venv\\Scripts\\python -m pip install -r requirements.txt` on Windows.
3. Start the API: `.venv\\Scripts\\uvicorn app.api:app --reload --port 8000`.
4. In a second terminal, start the UI: `.venv\\Scripts\\streamlit run app/ui.py`.
5. In **My workspace**, upload `data/synthetic/sample_policy.txt` as a policy and `data/synthetic/sample_bill.txt` as a bill.
6. Open **Analyze bill**, choose the bill, and run analysis. Review/edit rows, inspect source excerpts, and download a CSV.
7. In **History and feedback**, inspect the saved analysis and leave a demo feedback entry.

The API docs are at `http://localhost:8000/docs`. The default workspace label is `demo-family`.

## Docker

Build: `docker build -t sehatsaathi:dev .`
Run: `docker run --rm -p 8000:8000 -p 8501:8501 -v ${PWD}/data:/srv/sehatsaathi/data sehatsaathi:dev`

Open Streamlit at `http://localhost:8501` and the API at `http://localhost:8000`.

## Features in this local demo

- Upload `.txt`, `.md`, `.csv`, and text-based `.pdf` files, with an 8 MB and 30-page limit.
- Store extracted text and metadata in local SQLite, scoped by a demo workspace header.
- Parse simple bill lines formatted `description | amount`, categorise them, and flag exact repeats for review.
- Search saved policy text by transparent keyword matching and display retrieved excerpts/section references.
- Edit bill rows in the UI, download reviewed line items as CSV, inspect recent analyses, and save feedback.
- Run the synthetic category eval with `python evals/score_categories.py`.

## Important limitations

The workspace label is not authentication and must never be exposed as a secure multi-user service. OCR for scanned pages, semantic RAG/LLM, insurer/Google integration, production authentication, encryption at rest, production deletion/retention management, and cloud deployment are not implemented. Policy matching is a prototype and can miss relevant clauses; verify the full policy and contact the insurer. Do not upload real medical or insurance records. Use synthetic examples only.
