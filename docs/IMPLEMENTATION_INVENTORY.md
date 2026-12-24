# Implementation inventory

| Module | Status | Problems or limits | Required work | Completion criteria |
| --- | --- | --- | --- | --- |
| Accounts | Partially working | Email recovery needs SMTP; UI session may reset on refresh | Integrate reviewed identity and browser session persistence | Verified recovery, revocation and durable sessions in target environment |
| Dashboard | Working for reviewed data | Hospital, payment and policy totals require verified source fields | Validate data quality and currency assumptions | Charts match reviewed records and show empty states |
| Documents | Partially working | OCR accuracy depends on layout and language; no malware scanner | Evaluate representative synthetic scans and add scanning | Safe upload, retry, review and deletion pass target environment checks |
| Bill intelligence | Partially working | Duplicate matching uses description and amount; limited context | Extend quantity, date and unit price parsing | Explainable flags with source evidence and no fraud claims |
| Policy intelligence | Partially working | Explicit labels and lexical search are limited; semantic model is optional | Validate a local multilingual model and retrieval quality | Cited answers evaluated against representative policies |
| Comparison | Working within assumptions | Coverage, remaining limits and insurer approval cannot be inferred | Review rule semantics with domain experts | Every estimate records verified inputs and assumptions |
| Claims | Working for preparation | Checklist suggestions are not insurer submission | Validate insurer specific requirements | Persisted checklist and status with downloadable summary |
| Assistant | Partially working | Local excerpts; external model requires consent and credentials | Evaluate grounded responses, injection resistance and provider terms | Source attribution and fallback tests pass in approved environment |
| Interface | Partially working | Translation and accessibility need broader review | Test responsive layouts and assistive technologies | Keyboard, mobile and language journeys reviewed |
| Security | Requires improvement | No independent audit, durable security audit trail or malware scanning | Complete security and privacy controls | Independent review and operational drills pass |
| Deployment | Partially working | Render synthetic health checked; AWS template unprovisioned | Validate target infrastructure with approved budget | HTTPS, database, bootstrap and rollback verified in target |
| Tests | Working locally | PostgreSQL, live SMTP and live model calls not exercised locally | Run environment specific integration tests | Recorded evidence for each release gate |

## Delivery sequence

1. Preserve existing data and apply additive migrations.
2. Connect document processing, review and account scoped storage.
3. Add evidence retrieval, comparisons, claims and personalised insights.
4. Verify security boundaries, tests and handover documentation.
5. After budget approval, validate AWS and external integrations in a controlled environment.
