# SehatSathi production readiness

## Status

**The app is a polished synthetic-data capstone demo.** It now has a free-tier public deployment configuration and an optional PostgreSQL backend, but it is not safe to describe as a production health-data service. No hosted account is connected and no public URL has been created yet.

| Capstone area | Implemented here | Production gap |
|---|---|---|
| Human review and guardrails | Editable bill rows, confidence/review cues, source page citations, explicit human-verification copy, and no automatic coverage decisions | Validate the workflow with real users and establish a reviewed error/escalation policy before handling real records |
| AI optimization | Deterministic parsing and keyword retrieval run locally without model calls, tokens, or per-request model charges; synthetic fixture scores are reported by scripts | There is no AI model, OCR, measured real-world accuracy, or representative latency/cost evaluation |
| Production hardening | Separate non-root local Docker services, optional PostgreSQL, Render Blueprint, synthetic-only API guards, health checks, input caps, hashed session tokens, password hashing, host checks, CI and regression tests | Free hosted plan limits, local username/password auth, no restricted runtime database role, managed backup/restore, or independent security review |
| Observability and reliability | Request IDs, request logs, readiness, basic Prometheus-format metrics, and CI | Metrics are process-local; no centralized dashboards, alerting, trace export, SLOs, or tested recovery plan |

The configured public demo rejects custom uploads and free-text bill/policy inputs, permits edits only to bundled sample rows, and disables free-text feedback. It still stores account handles, password hashes, sessions, and synthetic analyses in the selected database. Do not upload or enter real patient, hospital, or insurance records. The UI and API do not send documents to a model provider.

## Current local topology

```mermaid
flowchart LR
  User[Browser] --> UI[Streamlit container :8501]
  UI --> API[FastAPI container :8000]
  API --> DB[(SQLite named volume)]
  API --> Logs[Request logs and process metrics]
```

`docker compose up --build` starts the UI and API as separate containers. The API is exposed on loopback for local API docs and checks, and its SQLite volume persists across container replacement. `GET /health/ready` checks the database; `GET /metrics` reports process-local counters. The Compose setup is for local development and a synthetic demonstration.

## Free public demo topology

```mermaid
flowchart LR
  Browser[Browser over HTTPS] --> Render[Render free Docker web service]
  Render --> UI[Streamlit on PORT]
  UI --> API[FastAPI on loopback]
  API --> Pooler[Supabase session pooler over TLS]
  Pooler --> PG[(Supabase Free PostgreSQL)]
```

The deployment config uses `DATABASE_URL` for PostgreSQL and keeps the database password in Render's secret environment prompt. Use the Supabase shared **Session pooler** string on port `5432`; it is IPv4-compatible. Do not put that string in GitHub or a message.

This free configuration is suitable for a public capstone walkthrough with synthetic examples only. Render free web services sleep after 15 minutes without traffic and have ephemeral filesystems. Supabase Free can pause a project after a week of low activity, has a 500 MB database limit, and does not include backups. Avoid adding a payment method; providers can pause/suspend a service at limits instead of allowing paid overage. Check current terms in [Render's free-service documentation](https://render.com/docs/free), [Supabase's pause documentation](https://supabase.com/docs/guides/platform/free-project-pausing), and [Supabase pricing](https://supabase.com/pricing).

## AWS path for a later production service

The target described in the project discussion is ECS on Fargate, ECR, a public HTTPS load balancer, RDS PostgreSQL, private S3 document storage, Cognito, CloudWatch, Secrets Manager, and GitHub Actions using OIDC. Implement these gates before placing real records in the service:

1. **Harden PostgreSQL access.** The app can use PostgreSQL via `DATABASE_URL`. Before real-data use, add versioned migrations, a restricted runtime role, private networking, managed backups, restore tests, and encryption controls.
2. **Keep document bytes out of the relational database.** Store originals in a private S3 bucket with KMS encryption, strict ownership checks, short-lived upload/download URLs, object-size/type verification, retention rules, and deletion propagation. Keep only required metadata in PostgreSQL.
3. **Replace demo authentication.** Integrate Cognito or an approved identity service, verify signed tokens in FastAPI, add account recovery and session revocation, and test authorization boundaries. Keep the demo username/password routes disabled in deployed configuration.
4. **Add the public edge and service network.** Use TLS at an Application Load Balancer, private ECS tasks, security groups with only necessary paths, a separate UI/API origin policy, and an explicit host allowlist.
5. **Move configuration to managed secrets.** Put database credentials and any future provider keys in Secrets Manager. Use task roles, GitHub Actions OIDC, and least-privilege IAM; do not commit access keys or use a root account.
6. **Complete observability and operations.** Export structured logs and metrics to CloudWatch, add alarms for 5xx responses, latency, task health, and database/storage capacity, define redaction, and test backup restore and account/document deletion.
7. **Run a privacy and security review.** Threat-model uploads and exports, test cross-account access, dependency and container scanning, TLS and secret handling, deletion, retention, and incident response. Obtain appropriate legal/privacy review for the intended location and data type.
8. **Automate deployment safely.** Extend CI to deploy immutable image digests to ECR and ECS only after checks pass; require protected GitHub environment approval for production rollout and preserve a rollback path.

The current code does not implement the RDS, S3, Cognito, CloudWatch, or ECS parts. The free Render/Supabase path is not equivalent to that production architecture. Shipping the free public demo does not make it a safe service for real health data.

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
| `DATABASE_URL` | Optional PostgreSQL connection string; use Supabase Session pooler on port 5432 | unset, so local SQLite is used |
| `SEHATSAATHI_DB_SSLMODE` | PostgreSQL TLS mode | `require` |
| `SEHATSAATHI_API_URL` | API URL used by Streamlit | `http://localhost:8000` |
| `SEHATSAATHI_SYNTHETIC_ONLY` | Reject custom document/text/note inputs; constrain review edits to sample rows | `false` locally; set `true` for public demo |
| `SEHATSAATHI_ALLOWED_HOSTS` | Comma-separated API Host header allowlist | `localhost,127.0.0.1,testserver` |
| `SEHATSAATHI_ALLOWED_ORIGINS` | Comma-separated CORS origins | local Streamlit origins |

Hosted values must be supplied through the deployment environment and never stored in Git. `DATABASE_URL` switches the store to PostgreSQL; the default local run stays on SQLite.

## What is still needed to publish the free demo

- A signed-in Render account and free Supabase project, connected in the provider dashboards.
- Copy the Supabase Session pooler connection string into the Render Blueprint's `DATABASE_URL` secret prompt. Do not paste credentials into chat or commit them.
- Keep `SEHATSAATHI_SYNTHETIC_ONLY=true` and avoid adding a payment method or accepting paid plan upgrades.
- Verify the hosted health check and synthetic sample flow after deploy.

The browser/account setup has not been completed because no Render or Supabase account connection is available in this workspace. Until those are connected, the local Compose app and CI remain the runnable environment.
