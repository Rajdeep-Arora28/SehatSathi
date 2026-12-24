# SehatSathi

SehatSathi helps families organise hospital bills, inspect policy wording, prepare claims and track expenses. It provides document explanations and conditional estimates for human review. It does not diagnose, determine coverage or submit claims.

## Interface preview

![SehatSathi workspace with synthetic expense data](docs/screenshots/overview.png)

[View the welcome screen](docs/screenshots/welcome.png)

## Start locally

On Windows, open PowerShell in the repository and run:

    powershell -ExecutionPolicy Bypass -File scripts/run-local.ps1

Open http://localhost:8501. API documentation is at http://localhost:8000/docs. Create an account, then load the bundled examples or upload your own **synthetic** PDF, JPG or PNG files. Use separate accounts for bundled examples and other documents.

For other systems, create a Python 3.12 virtual environment, install `requirements.txt`, and run these in separate terminals:

    uvicorn app.api:app --host 127.0.0.1 --port 8000
    streamlit run app/ui.py

## Workflow

1. Add a bill and policy in **Documents**. Image and scanned PDF extraction runs locally in a background job. Refresh the status, then review extracted fields and lines against the original.
2. In **Bill review**, correct line items and save. Review consistency checks and repeated charges.
3. Use **Compare** to see matching policy wording. A match is not an eligibility decision. Conditional estimates require a verified, source linked co-payment and explicitly confirmed assumptions.
4. Ask questions in **Assistant**. Local search returns source excerpts. An optional external model can explain excerpts only when configured and consented to for each request.
5. Create and update a **Claims** checklist. Download its CSV summary. **History** contains bill reports and exports.
6. Manage profile, language, family, passwords and reminders in **Settings**. Email verification and recovery require an SMTP service.

## Deployment

- `docker compose up --build` starts the local UI and API with a persistent SQLite volume.
- The existing [Render service](https://sehatsaathi-demo.onrender.com) is configured for synthetic records only. Its free tier has limitations, including database expiry and no backups; review [Render limits](https://render.com/docs/free).
- [AWS deployment guide](docs/DEPLOYMENT_GUIDE.md) describes the unprovisioned CloudFormation stack, prerequisites, costs and rollback. AWS resources can cost money; obtain approval before creating them.

## Documentation

- [Architecture](docs/architecture.md) · [Project guide](docs/PROJECT_GUIDE.md) · [API](docs/API_DOCUMENTATION.md)
- [Database](docs/DATABASE_SCHEMA.md) · [AI and OCR pipeline](docs/AI_PIPELINE.md) · [Security](docs/SECURITY.md)
- [Environment](docs/ENVIRONMENT_SETUP.md) · [Testing](docs/TESTING_GUIDE.md) · [Deployment](docs/DEPLOYMENT_GUIDE.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Production readiness](docs/PRODUCTION_READINESS.md)
- [Updated project blueprint](output/pdf/SehatSathi_Project_Blueprint.pdf)

## Safety boundary

Use synthetic records. Local SQLite and document blobs are not encrypted by the application. The hosted configuration rejects custom documents and free text. This project has not undergone independent security, privacy or regulatory review and is not approved for real patient data.

## Checks

    pip install -r requirements-dev.txt
    python -m pytest -q
    python evals/score_categories.py
    python evals/score_bill_text.py
