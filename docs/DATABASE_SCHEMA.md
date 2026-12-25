# Database schema

SQLite is the local default. Set DATABASE_URL for PostgreSQL. The application creates its base tables and applies additive migrations recorded in schema_migrations at startup. Back up before upgrades.

| Tables | Purpose |
| --- | --- |
| browser_keys | Migration 10 binds a random browser namespace and device storage key to each account. Deletion cascades with the user. |
| users, sessions | Password hashes and hashed, expiring bearer tokens |
| documents, analyses, feedback | Owned document text, bill review results and feedback |
| claims, claim_items | User reported claim status and checklist state |
| preferences, profiles, family_members | Language, profile and family settings |
| document_assets, document_jobs | Original bytes, SHA-256 deduplication, job leases and extraction facts |
| policy_chunks | Page references and sparse word vectors for policy search |
| policy_vectors | Optional local semantic vectors keyed by model revision |
| document_family | Account scoped document assignment to family members |
| conversations, messages | Owner scoped conversation history and source excerpts |
| auth_codes, auth_limits | Hashed one use codes and rate counters |
| ai_usage | Daily request budgets for optional external AI |
| notification_reads, workspace_modes | Reminder read state and example isolation |
| audit_events | Minimal operational events without document contents |

Foreign keys cascade from users and documents where defined. Deleting a document removes its analysis, original, indexed chunks and conversations containing its excerpts. Claim document links become null. Deleting an account removes its records. Backups and external mail systems have separate retention requirements.

Document originals are capped at 8 MB. Database blobs are a simple deployment choice for small workloads; migrate to private object storage before scaling. Encryption at rest must be provided by the host or database platform.
