# Production readiness

## Public deployment

The public React and FastAPI site is suitable for synthetic evaluation. Browser OCR uses English text recognition. The free service can sleep and its PostgreSQL database has a fixed expiry date. Before opening to patient records, arrange persistent storage, test recovery of account keys, evaluate extraction quality on representative documents, review data handling and complete independent security and privacy assessments.

## Implemented

The application includes owner scoped accounts, local OCR jobs, editable extraction, bill checks, page linked policy search, conditional comparisons, claim preparation, expense charts and settings. It has additive migrations, local tests, a synthetic public configuration and an unprovisioned AWS template.

## Release gates

| Gate | Status |
| --- | --- |
| Synthetic workflow | Available; run the test suite and verify the deployed revision |
| PostgreSQL integration | Supported; validate against the target database before release |
| External AI and SMTP | Disabled by default; live credentials and provider review required |
| AWS | Template linted locally; no stack or public AWS URL created |
| Real health data | Not approved; independent security and privacy review required |
| Operational controls | Distributed monitoring, durable audit, retention, restore drills and incident response remain required |
| Accessibility and OCR quality | Broader browser, assistive technology and representative synthetic evaluation required |

## Data and cost boundary

Use synthetic documents only. Render free services may sleep and free databases may expire. Check the current provider terms. AWS infrastructure and external model calls can incur charges; do not enable them without an approved budget. Budget alerts are not hard limits.

The app does not submit claims or guarantee coverage. Local search is lexical and OCR can be inaccurate. Confirm document interpretations with the insurer.
