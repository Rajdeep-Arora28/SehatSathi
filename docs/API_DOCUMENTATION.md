# API documentation

## Public browser interface

The same-origin website uses an HttpOnly session cookie. Send `X-SehatSathi: 1` on mutations. Public routes are defined in [app/site.py](../app/site.py). Personal document processing runs entirely in the browser. Use the site for testing instead of copying session responses, which include sensitive account key material.

| Path | Purpose |
| --- | --- |
| GET /health/live and /health/ready | Check frontend liveness and database readiness separately |
| GET /web/session | Resume the current account or return null |
| POST /web/auth/register and /web/auth/login | Establish a browser session |
| POST /web/logout and DELETE /web/account | Revoke the session or remove the account |
| GET /web/example | Fetch the two fictional documents |
| POST /web/examples and GET /web/history | Initialize and read signed-in synthetic records |
| POST /web/review/{document_id} and PUT /web/review/{analysis_id} | Analyze a sample and save reviewed rows |

## Classic local API

Interactive schemas are available at /docs and /openapi.json on the local API. Except registration, login, recovery configuration and reset, workspace routes require an Authorization: Bearer token. All resource lookups are scoped to the authenticated account.

| Method and path | Purpose |
| --- | --- |
| POST /api/auth/register, /api/auth/login, /api/auth/logout | Create, open or revoke a session |
| DELETE /api/account | Delete the account and owned application records |
| GET, PUT /api/account/profile | Read or edit profile |
| POST /api/account/family | Add a family member |
| PUT, DELETE /api/account/family/{id} | Edit or remove a member |
| PUT /api/account/documents/{id}/family | Assign an owned document to a family member |
| GET /api/account/recovery-config | Check whether email recovery is available |
| POST /api/account/email/request, /api/account/email/verify | Send and verify an email code |
| POST /api/account/password/reset-request, /api/account/password/reset | Request and consume a recovery code |
| POST /api/account/password/change | Change a password and revoke sessions |
| GET /api/account/notifications; POST /api/account/notifications/read | Read and mark reminders |
| GET /api/account/audit | Read recent account activity |
| GET /api/preferences; PUT /api/preferences | Read or save language |
| GET /api/documents; DELETE /api/documents/{id} | List or delete documents |
| POST /api/documents/upload | Legacy text and selectable PDF upload |
| GET /api/documents/{id}/preview | Preview extracted text |
| POST /api/demo/sample-workspace | Load bundled synthetic examples |
| POST /api/processing/upload | Queue a PDF, JPEG or PNG; multipart kind and file |
| GET /api/processing; GET /api/processing/{id} | List jobs or read status and extraction |
| POST /api/processing/{id}/retry | Retry a failed job |
| PUT /api/processing/{id}/review | Verify or correct fields and lines |
| GET /api/processing/{id}/original | Download the owned original |
| POST /api/documents/{id}/analyze | Create a bill analysis |
| GET /api/analyses; PUT /api/analyses/{id}/review | List and save bill reviews |
| GET /api/analyses/{id}/report.pdf, /api/analyses/{id}/report.csv | Download review reports |
| GET /api/analytics, /api/summary | Read workspace totals and activity |
| GET, POST /api/claims; GET, PUT, DELETE /api/claims/{id} | Manage claim preparation |
| GET /api/claims/{id}/report.csv | Download claim summary |
| POST /api/comparison, /api/comparison/estimate | Compare a reviewed bill and policy; calculate a confirmed scenario |
| GET /api/assistant/config, /api/assistant/conversations | Read assistant settings and history |
| POST /api/assistant/ask | Ask with selected document IDs and optional consent |
| GET, DELETE /api/assistant/conversations/{id} | Read or delete a conversation |
| GET, POST /api/feedback | Read or submit feedback |
| GET /health/ready, /metrics | Readiness and process metrics |

Legacy endpoints for text parsing and policy retrieval remain available in local mode. Public synthetic mode rejects custom text and uploads. For exact schemas, constraints and response codes, use OpenAPI. A 409 can indicate a duplicate upload or a workspace mode conflict; a 422 indicates invalid input.
