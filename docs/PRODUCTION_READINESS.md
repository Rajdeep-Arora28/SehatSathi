# SehatSathi production readiness

## Status

**The app is a polished, Dockerized capstone demo. It is not safe to describe it as a production health-data service yet.** It is currently designed for synthetic data on one machine.

| Capstone area | Implemented here | Production gap |
|---|---|---|
| Human review and guardrails | Editable bill rows, confidence/review cues, source page citations, explicit human-verification copy, and no automatic coverage decisions | Validate the workflow with real users and establish a reviewed error/escalation policy before handling real records |
| AI optimization | Deterministic parsing and keyword retrieval run locally without model calls, tokens, or per-request model charges; synthetic fixture scores are reported by scripts | There is no AI model, OCR, measured real-world accuracy, or representative latency/cost evaluation |
| Production hardening | Separate non-root Docker services, local persistent volume, health checks, input caps, hashed session tokens, password hashing, host checks, CI and regression tests | SQLite/local auth, single-host storage, process-local login throttling, no public cloud deployment, backup/restore, or independent security review |
| Observability and reliability | Request IDs, request logs, readiness, basic Prometheus-format metrics, and CI | Metrics are process-local; no centralized dashboards, alerting, trace export, SLOs, or tested recovery plan |

Do not expose the current demo publicly or upload real patient, hospital, or insurance records. The UI and API do not send documents to a model provider.

## Current local topology

```mermaid
flowchart LR
  User[Browser] --> UI[Streamlit container :8501]
  UI --> API[FastAPI container :8000]
  API --> DB[(SQLite named volume)]
  API --> Logs[Request logs and process metrics]
```

`docker compose up --build` starts the UI and API as separate containers. The API is exposed on loopback for local API docs and checks, and its SQLite volume persists across container replacement. `GET /health/ready` checks the database; `GET /metrics` reports process-local counters. The Compose setup is for local development and a synthetic demonstration.

## AWS deployment path

The target described in the project discussion is ECS on Fargate, ECR, a public HTTPS load balancer, RDS PostgreSQL, private S3 document storage, Cognito, CloudWatch, Secrets Manager, and GitHub Actions using OIDC. Implement these gates before placing real records in the service:

1. **Replace the SQLite boundary.** Add a PostgreSQL adapter and schema migrations, test transaction behavior, and provision a private RDS instance with encryption, backups, private networking, and narrowly scoped application access.
2. **Keep document bytes out of the relational database.** Store originals in a private S3 bucket with KMS encryption, strict ownership checks, short-lived upload/download URLs, object-size/type verification, retention rules, and deletion propagation. Keep only required metadata in PostgreSQL.
3. **Replace demo authentication.** Integrate Cognito or an approved identity service, verify signed tokens in FastAPI, add account recovery and session revocation, and test authorization boundaries. Keep the demo username/password routes disabled in deployed configuration.
4. **Add the public edge and service network.** Use TLS at an Application Load Balancer, private ECS tasks, security groups with only necessary paths, a separate UI/API origin policy, and an explicit host allowlist.
5. **Move configuration to managed secrets.** Put database credentials and any future provider keys in Secrets Manager. Use task roles, GitHub Actions OIDC, and least-privilege IAM; do not commit access keys or use a root account.
6. **Complete observability and operations.** Export structured logs and metrics to CloudWatch, add alarms for 5xx responses, latency, task health, and database/storage capacity, define redaction, and test backup restore and account/document deletion.
7. **Run a privacy and security review.** Threat-model uploads and exports, test cross-account access, dependency and container scanning, TLS and secret handling, deletion, retention, and incident response. Obtain appropriate legal/privacy review for the intended location and data type.
8. **Automate deployment safely.** Extend CI to deploy immutable image digests to ECR and ECS only after checks pass; require protected GitHub environment approval for production rollout and preserve a rollback path.

The current code does not implement the RDS, S3, Cognito, CloudWatch, or ECS parts. Shipping a public URL before these data and access-control changes would incorrectly present a local demo as a safe health-data service.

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
| `SEHATSAATHI_API_URL` | API URL used by Streamlit | `http://localhost:8000` |
| `SEHATSAATHI_ALLOWED_HOSTS` | Comma-separated API Host header allowlist | `localhost,127.0.0.1,testserver` |
| `SEHATSAATHI_ALLOWED_ORIGINS` | Comma-separated CORS origins | local Streamlit origins |

Production values must be supplied by the deployment environment, not stored in Git. The current API uses SQLite regardless of environment; setting an RDS URL does not switch databases.

## What is still needed to publish the AWS deployment

- An AWS account and selected region.
- A least-privilege deploy role connected through GitHub OIDC or an approved AWS integration; no root credentials or long-lived access keys.
- Owner approval for the expected AWS spend and an expiry/cleanup plan for the capstone environment.
- Completion of the database, storage, authentication, and privacy gates above.

Until those are available, the reproducible local Compose app and CI checks are the delivered runnable environment.
