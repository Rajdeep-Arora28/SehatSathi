# Security and privacy

## Current controls

- Salted PBKDF2-HMAC-SHA256 password hashes; random bearer sessions stored as SHA-256 digests and expired after 12 hours.
- Owner checks in the API for documents, jobs, claims, profiles and conversations. Parameterized SQL and escaped interface content.
- Private original file access, type and size checks, image and PDF limits, isolated OCR process and job timeout.
- Security response headers, configured host and CORS allowlists, request IDs and basic rate limits.
- Minimal database audit events record route templates, status and request IDs for mutations and downloads. Request bodies and raw URLs are excluded. Audit writes are best effort; production needs durable delivery and retention controls.
- One use, expiring email codes are stored as digests. Password reset revokes sessions. SMTP requires TLS and an authentication secret.
- External AI is disabled unless configured and explicitly consented to for each request. No API keys are stored in the repository.
- Hosted synthetic mode rejects custom documents, notes and profile data. Bundled examples and user documents use separate accounts.

## Data handling

The application stores documents, extracted text, conversations and profiles in the database. SQLite is not encrypted by the app. Configure encrypted disks or managed database encryption, encrypted backups and access controls. Document deletion removes associated analyses and conversations containing its excerpts. Account deletion removes owned application records. Backup expiry and third party retention are separate.

## Before real patient data

This is not an independently audited or certified health data service. Establish legal basis and retention policy, encryption and key management, verified identity and recovery, distributed abuse protection, malware scanning, security monitoring and durable audit trails. Perform penetration testing, restore drills and privacy review. Review provider agreements before sending sensitive data externally. Do not enable real records on the public deployment until these gates are met.

## Operational precautions

Never commit secrets. Use a secret manager and restrict access to database and mail credentials. Limit network exposure. Rotate credentials and invalidate sessions after an incident. Logs should never contain document text, passwords, tokens or email codes.
