# Environment setup

## Public site

Use Python 3.12 and Node.js 24. On Windows, `scripts/run-web.ps1` installs dependencies, builds the frontend and runs the single web service locally on port 8501. Once installed, pass `-SkipInstall` to reuse the dependencies. The launcher defaults to a separate `data/site.sqlite3` file. See the [README](../README.md) for Docker and manual commands.

## Backend and classic interface

Python 3.12 is the reference runtime. Install requirements.txt in a virtual environment. Install requirements-dev.txt for tests. The local PowerShell launcher starts the API and UI.

Environment variables must be exported to the process. The application does not automatically load .env files. Never commit an actual .env or secret.

| Variable | Default or purpose |
| --- | --- |
| SEHATSAATHI_DB | Local SQLite path, data/sehatsaathi.sqlite3 |
| DATABASE_URL | PostgreSQL connection URL; takes precedence |
| SEHATSAATHI_DB_HOST, SEHATSAATHI_DB_USER, SEHATSAATHI_DB_PASSWORD, SEHATSAATHI_DB_NAME | Alternative PostgreSQL settings for injected secrets |
| SEHATSAATHI_DB_SSLMODE | PostgreSQL TLS mode; require by default |
| SEHATSAATHI_REQUIRE_POSTGRES | Refuse combined startup without PostgreSQL |
| SEHATSAATHI_SYNTHETIC_ONLY | Reject custom content on public deployments |
| SEHATSAATHI_API_URL | API address used by Streamlit |
| SEHATSAATHI_UI_BIND_ADDRESS, PORT | Combined service UI bind address and port |
| SEHATSAATHI_ALLOWED_HOSTS, SEHATSAATHI_ALLOWED_ORIGINS | API host and CORS allowlists |
| SEHATSAATHI_WORKER_ENABLED | Set false to disable the embedded document worker |
| SEHATSAATHI_ENABLE_EXTERNAL_AI | Explicit opt in to external explanations |
| OPENAI_API_KEY, SEHATSAATHI_OPENAI_MODEL | Server only provider key and model |
| SEHATSAATHI_AI_DAILY_USER_LIMIT, SEHATSAATHI_AI_DAILY_TOTAL_LIMIT | Daily request caps, defaults 5 and 25 |
| SEHATSAATHI_EMBEDDING_PATH, SEHATSAATHI_EMBEDDING_VERSION | Optional local sentence model directory and immutable revision |
| SEHATSAATHI_EMBEDDING_QUERY_PREFIX, SEHATSAATHI_EMBEDDING_PASSAGE_PREFIX | Optional model specific prefixes |
| SEHATSAATHI_SMTP_HOST, SEHATSAATHI_SMTP_PORT, SEHATSAATHI_MAIL_FROM | SMTP STARTTLS server, port and sender |
| SEHATSAATHI_SMTP_USER, SEHATSAATHI_SMTP_PASSWORD | Optional SMTP credentials |
| SEHATSAATHI_AUTH_SECRET | At least 32 random characters for keyed rate identifiers and email recovery |

Email is unavailable until SMTP host, sender and authentication secret are configured. Do not place secrets in client code. Keep external AI disabled unless provider costs and data handling have been reviewed.
