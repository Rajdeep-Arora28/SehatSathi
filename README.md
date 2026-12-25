# SehatSathi

[Open SehatSathi](https://sehatsaathi-demo.onrender.com) · [Mobile preview](docs/screenshots/mobile.png) · [Bill review](docs/screenshots/review.png) · [Dashboard](docs/screenshots/overview.png)

![SehatSathi home page](docs/screenshots/welcome.png)

SehatSathi helps families check hospital charges, find policy wording and prepare the paperwork for a claim. Start in English or Hindi with **Review my bill** or try the bundled fictional records. Use synthetic documents while evaluating this project.

## Follow a bill through the site

1. Open a PDF, JPG, PNG or text file in **Hospital bills**. The browser reads the document, using English OCR for images and scanned pages. Files can be up to 8 MB and PDFs up to 30 pages.
2. Check the amounts and categories against the original. Review possible duplicates and the difference from the printed total. Correct the lines and save.
3. Open **Policies**, add a policy and choose **Compare**. Inspect the matching passages and page numbers. **Ask Sathi** retrieves excerpts from the documents.
4. Build a cashless or reimbursement checklist in **Claims**. Tick the documents you have, update progress, download a CSV or print to PDF. The hospital or insurer handles submission and coverage decisions.
5. Group records by family member in **Settings**. Check expenses and open claims in **Overview**.

## Where the records live

| Workspace | Persistence |
| --- | --- |
| Guest | Personal reviews stay in this tab. Export them before closing it. |
| Signed in | Personal reviews, extracted text, messages and family records stay encrypted in this browser. The server supplies the account key. Clearing site data or losing the key can make records unrecoverable. |
| Sample workspace | Fictional records stay separate. Signed-in sample activity, accounts and language preferences use the server database. |

The browser processes files locally. It discards the original bytes after reading. Personal records do not sync across devices. OCR and policy matching can miss details. The project has not undergone independent privacy, security or clinical review for patient data.

## Start locally

Use Docker Compose from the repository root.

    docker compose up --build

Open [localhost:8501](http://localhost:8501). Compose runs one web container and keeps SQLite on its own named volume.

On Windows with Python 3.12 and Node.js 24, run the web launcher in PowerShell.

    powershell -ExecutionPolicy Bypass -File scripts/run-web.ps1

For an existing virtual environment, the manual steps are

    python -m pip install -r requirements.txt
    npm ci --prefix web --ignore-scripts
    npm run build --prefix web
    python -m app.serve

Use an isolated database for each deployment. The separate classic Streamlit interface and bearer-token API are available through `scripts/run-local.ps1` or `docker compose --profile classic up --build`. With Compose they use ports 8502 and 8000. That local development workflow supports additional server-side document processing, optional AI and SMTP.

## Deployment and checks

The Docker image serves React and FastAPI together. [Render](https://sehatsaathi-demo.onrender.com) runs the public service with PostgreSQL. Free hosting can sleep and the [free database expires](https://render.com/docs/free). See the [deployment guide](docs/DEPLOYMENT_GUIDE.md) before relying on account persistence. AWS infrastructure is an optional template that can incur charges.

    pip install -r requirements-browser.txt
    python -m playwright install chromium
    python scripts/site_journey.py
    python -m pytest -q

## Documentation

- [Architecture](docs/architecture.md) · [Database](docs/DATABASE_SCHEMA.md) · [API](docs/API_DOCUMENTATION.md)
- [Testing](docs/TESTING_GUIDE.md) · [Security](docs/SECURITY.md) · [Production readiness](docs/PRODUCTION_READINESS.md)
- [Project guide](docs/PROJECT_GUIDE.md) · [Original blueprint](output/pdf/SehatSathi_Project_Blueprint.pdf) · [Artwork](docs/ILLUSTRATION.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
