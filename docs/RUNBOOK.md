# Operator runbook

## Hosted website

See the [release procedure](DEPLOYMENT_GUIDE.md#web-release-procedure). Check `/health/live` and `/health/ready` separately. If liveness succeeds while readiness fails, check database availability and expiry. Account endpoints will be unavailable. Keep the original database intact and restore it before expecting previous account keys to work.

## Classic local workflow

Start with scripts/run-local.ps1 on Windows or follow ENVIRONMENT_SETUP.md. Open the UI on port 8501 and API docs on port 8000. Use synthetic records. Create a separate account for bundled examples and custom files.

Upload a PDF or image, refresh its status, inspect the extraction and save corrections. Review the bill, compare policy wording, prepare a claim and download the summary. Check the assistant citations against the originals.

## Health checks

- GET /health reports API liveness.
- GET /health/ready checks database connectivity.
- GET /metrics returns process counters.
- The combined service exposes /_stcore/health for its UI.

Request logs use route templates and request IDs. Audit events record minimal action metadata. Neither is a substitute for monitored production audit delivery.

## Troubleshooting

- Sign-in: check credentials and wait after repeated failures.
- Upload: verify the file signature, 8 MB size limit and PDF page limit. Retry failed jobs from Documents.
- OCR: check worker status and available memory. A failed extraction can be corrected after a successful retry.
- Policy search: inspect the source wording. Lexical search can miss relevant clauses; check model configuration if semantic search is enabled.
- Email: verification and reset require the configured SMTP service and authentication secret.
- External AI: check the provider configuration and daily request limits. Failed calls fall back to local excerpts.
- Hosted service: inspect the deployment revision and database readiness before declaring a release healthy.

## Hosting

See DEPLOYMENT_GUIDE.md for Render and AWS setup, cost gates and rollback. Keep public services synthetic only. Back up and test restoration before any database change. Use account deletion for individual records; backup retention is a separate operational task.
