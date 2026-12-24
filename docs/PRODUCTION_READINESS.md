# SehatSathi production readiness

## Status

**The app is a synthetic-data capstone project.** The free-tier Render service is live at [https://sehatsaathi-demo.onrender.com](https://sehatsaathi-demo.onrender.com) with a PostgreSQL backend. It is not safe to describe as a production health-data service.

| Capstone area | Implemented here | Production gap |
|---|---|---|
| Human review and guardrails | Editable bill rows, confidence/review cues, source page citations, explicit human-verification copy, and no automatic coverage decisions | Validate the workflow with real users and establish a reviewed error/escalation policy before handling real records |
| AI optimization | Deterministic parsing and keyword retrieval run locally without model calls, tokens, or per-request model charges; synthetic fixture scores are reported by scripts | There is no AI model, OCR, measured real-world accuracy, or representative latency/cost evaluation |
| Production hardening | Separate non-root local Docker services, optional PostgreSQL, Render Blueprint, synthetic-only API guards, health checks, input caps, hashed session tokens, password hashing, host checks, CI and regression tests | Free hosted plan limits, local username/password auth, no restricted runtime database role, managed backup/restore, or independent security review |
| Observability and reliability | Request IDs, request logs, readiness, basic Prometheus-format metrics, and CI | Metrics are process-local; no centralized dashboards, alerting, trace export, SLOs, or tested recovery plan |

The configured public service rejects custom uploads and free-text bill/policy inputs, permits edits only to bundled sample rows, and disables free-text feedback. It still stores account handles, password hashes, sessions, and synthetic analyses in the selected database. Do not upload or enter real patient, hospital, or insurance records. The UI and API do not send documents to a model provider.

## Current local topology

```mermaid
flowchart LR
  User[Browser] --> UI[Streamlit container :8501]
  UI --> API[FastAPI container :8000]
  API --> DB[(SQLite named volume)]
  API --> Logs[Request logs and process metrics]
```

`docker compose up --build` starts the UI and API as separate containers. The API is exposed on loopback for local API docs and checks, and its SQLite volume persists across container replacement. `GET /health/ready` checks the database; `GET /metrics` reports process-local counters. The Compose setup is for local development and a synthetic walkthrough.

## Free public hosting topology

```mermaid
flowchart LR
  Browser[Browser over HTTPS] --> Render[Render free Docker web service]
  Render --> UI[Streamlit on PORT]
  UI --> API[FastAPI on loopback]
  API --> PG[(Render Free PostgreSQL)]
```

The Blueprint provisions the database and links its private connection string to `DATABASE_URL` with a Render `fromDatabase` reference. Both resources use the same region, so the app connects over Render's private network. Render manages the database password; it is not stored in the repository.

This free configuration is suitable for a public capstone walkthrough with synthetic examples only. Render free web services sleep after 15 minutes without traffic and have ephemeral filesystems. The free Postgres database has a 1 GB limit, expires after 30 days, and has no backups or managed connection pooling. Export any sample records you want to preserve before expiry. Do not upgrade to a paid plan or use real health records. Check [Render's current free-service limits](https://render.com/docs/free) and [PostgreSQL connection guidance](https://render.com/docs/postgresql-creating-connecting).

## AWS path for a later production service

The target described in the project discussion is ECS on Fargate, ECR, a public HTTPS load balancer, RDS PostgreSQL, private S3 document storage, Cognito, CloudWatch, Secrets Manager, and GitHub Actions using OIDC. Implement these gates before placing real records in the service:

1. **Harden PostgreSQL access.** The app can use PostgreSQL via `DATABASE_URL`. Before real-data use, add versioned migrations, a restricted runtime role, private networking, managed backups, restore tests, and encryption controls.
2. **Keep document bytes out of the relational database.** Store originals in a private S3 bucket with KMS encryption, strict ownership checks, short-lived upload/download URLs, object-size/type verification, retention rules, and deletion propagation. Keep only required metadata in PostgreSQL.
3. **Replace local authentication.** Integrate Cognito or an approved identity service, verify signed tokens in FastAPI, add account recovery and session revocation, and test authorization boundaries. Keep the local username/password routes disabled in deployed configuration.
4. **Add the public edge and service network.** Use TLS at an Application Load Balancer, private ECS tasks, security groups with only necessary paths, a separate UI/API origin policy, and an explicit host allowlist.
5. **Move configuration to managed secrets.** Put database credentials and any future provider keys in Secrets Manager. Use task roles, GitHub Actions OIDC, and least-privilege IAM; do not commit access keys or use a root account.
6. **Complete observability and operations.** Export structured logs and metrics to CloudWatch, add alarms for 5xx responses, latency, task health, and database/storage capacity, define redaction, and test backup restore and account/document deletion.
7. **Run a privacy and security review.** Threat-model uploads and exports, test cross-account access, dependency and container scanning, TLS and secret handling, deletion, retention, and incident response. Obtain appropriate legal/privacy review for the intended location and data type.
8. **Automate deployment safely.** Extend CI to deploy immutable image digests to ECR and ECS only after checks pass; require protected GitHub environment approval for production rollout and preserve a rollback path.

The current code does not implement the RDS, S3, Cognito, CloudWatch, or ECS parts. The free Render path is not equivalent to that production architecture. Shipping the free public service does not make it a safe service for real health data.

## AI/RAG gate

The current policy matcher is transparent keyword overlap, not AI or RAG. It can miss relevant clauses and only shows candidate source text. To add model-backed explanations safely:

- Keep retrieval and citations grounded in the user's selected policy and retain exact page/section references.
- Require explicit per-operation consent before sending any document text to an external provider; disclose provider and retention terms first.
- Minimize or redact document text, set timeouts and request-size caps, and never send account credentials or unrelated records.
- Treat model output as a draft, validate its schema, show uncertainty, and require a person to review it.
- Measure extraction quality, citation correctness, abstention, latency, and cost on a separate reviewed synthetic dataset before enabling it.
- Keep provider choice and API keys optional; no key or model service is configured in this repository.

## Configuration reference

| Variable | Purpose | Local default |
|---|---|---|
| `SEHATSAATHI_DB` | SQLite database path | `data/sehatsaathi.sqlite3` |
| `DATABASE_URL` | Optional PostgreSQL connection string; Render Blueprint supplies its internal database URL | unset, so local SQLite is used |
| `SEHATSAATHI_DB_SSLMODE` | PostgreSQL TLS mode | `require` |
| `SEHATSAATHI_API_URL` | API URL used by Streamlit | `http://localhost:8000` |
| `SEHATSAATHI_SYNTHETIC_ONLY` | Reject custom document/text/note inputs; constrain review edits to sample rows | `false` locally; set `true` for public hosting |
| `SEHATSAATHI_ALLOWED_HOSTS` | Comma-separated API Host header allowlist | `localhost,127.0.0.1,testserver` |
| `SEHATSAATHI_ALLOWED_ORIGINS` | Comma-separated CORS origins | local Streamlit origins |

Hosted values must be supplied through the deployment environment and never stored in Git. `DATABASE_URL` switches the store to PostgreSQL; the default local run stays on SQLite.

## Free hosting operations

The Blueprint is already connected to the GitHub repository's `main` branch and provisions one free web service and one free database. It wires the private database connection automatically. Keep `SEHATSAATHI_SYNTHETIC_ONLY=true` and avoid paid plan upgrades.

After a push, check the Render deploy status and confirm the hosted health check before sharing the preview. Follow the synthetic sample walkthrough in the [runbook](RUNBOOK.md). Render free web services sleep after 15 idle minutes, and the free database expires after 30 days; keep synthetic data only and export any records you need before expiry.
