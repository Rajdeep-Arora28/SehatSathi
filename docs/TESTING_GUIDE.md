# Testing guide

## Public site

Use a disposable local database and synthetic records. With Python 3.12 and Node.js 24 installed, run the following from the project root.

~~~text
pip install -r requirements-browser.txt
npm ci --prefix web --ignore-scripts
npm run build --prefix web
python -m playwright install chromium
python scripts/site_journey.py
python -m pytest tests/test_site.py -q
~~~

The browser journey starts its own temporary site. It simulates an account outage, then covers a text bill, duplicate correction, a two-page policy, comparison, claims, downloads, local storage, login, sample APIs, real image OCR and a mobile Hindi view. The simulated outage produces one expected HTTP 503. The script checks for fixture names and markers in browser requests. This is a regression check with synthetic fixtures, not a general privacy audit.

The site API tests exercise session cookies, owner isolation, account recreation and database recovery. CI also runs them against a disposable PostgreSQL database.

## Backend and classic interface

Install development dependencies and run:

~~~text
pip install -r requirements-dev.txt
python -m pytest -q
python evals/score_categories.py
python evals/score_bill_text.py
~~~

Tests cover authentication, ownership, persistence, migrations, claims, file validation, real local OCR of generated synthetic images, extraction review, policy retrieval, conditional calculations, provider failure boundaries, account recovery and Streamlit navigation. External email and AI calls are replaced by test doubles in tests only.

The OCR test loads local models and can take longer on a small machine. Use a fresh temporary database for manual API tests. The test suite uses isolated temporary databases for new integration tests; legacy API tests use SEHATSAATHI_DB if set.

Validate the AWS template without creating resources:

~~~text
pip install cfn-lint
cfn-lint infra/aws/stack.yaml
~~~

CI also checks Python compilation, synthetic evaluations, Docker configuration and image build. Browser layout and accessibility need a real browser review at multiple widths. PostgreSQL, SMTP and live provider behavior require separate integration environments; local SQLite tests do not prove those services work.

## Browser and PostgreSQL checks

Install requirements-browser.txt and run python -m playwright install chromium, then python scripts/browser_smoke.py. To use an installed Chrome, pass --executable with its path. The script starts disposable local services, exercises registration, review, comparison, claims and assistant, and checks narrow viewport overflow.

The PostgreSQL CI job uses a disposable PostgreSQL 16 service. To run it locally, point SEHATSAATHI_TEST_POSTGRES_URL at a disposable database and run python -m pytest tests/test_postgres.py -q. The test disables TLS only for that disposable connection. Live SMTP and model quality still require separate validation.
