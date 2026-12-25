# Security and privacy

## Public site

The public site reads personal files inside the browser. The browser stores extracted text, corrections, family names, questions and claims. Guest records use session storage and can survive a tab restore. Signed-in records use AES-GCM in IndexedDB with a random IV per save and an account-specific key served after authentication. A revision check prevents a second tab from overwriting newer records. The key is stored in the server database, so this design does not provide end-to-end encryption. An active browser session can read the records.

Server sessions use HttpOnly, SameSite=Strict cookies, with Secure and a host-only prefix on Render. Mutations require an application header and reject cross-site browser requests. The public app exposes sample workflows and account services. Uploaded personal files are processed without a server upload route. Browser reports and CSV files are ordinary downloads. Store exported files separately and protect them.

Account deletion removes the account key and the current browser's encrypted record through the UI. Other devices may retain inaccessible ciphertext. Losing the server key or clearing site storage makes the corresponding record unavailable. Do not use patient data pending independent review.

## Shared and classic API controls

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
