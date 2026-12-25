# Project guide

## Public site

Follow the [web walkthrough](../README.md#follow-a-bill-through-the-site) for the deployed React UI. A guest can start with a synthetic file. Sign-in enables encrypted local storage and a separate server-backed sample workspace. Language preferences and sample activity follow the account. Personal reviews stay on the original device and browser.

## Classic local user journey

1. Register and sign in. Choose English or Hindi; the preference is saved to the account.
2. Load the bundled example workspace or upload your own synthetic records. The two modes use separate accounts.
3. For PDF, JPG and PNG files, wait for processing to become ready. Review extracted fields and bill lines against the original. Blank fields mean unknown.
4. Review bill lines, correct categories and amounts, and save. Look at duplicate flags and consistency checks.
5. Compare a saved bill with a policy. Inspect source excerpts and page numbers. A conditional estimate requires a verified co-payment and explicit confirmation of assumptions.
6. Ask the assistant about selected documents or claims. Local search returns excerpts; optional external explanations require consent.
7. Create a cashless or reimbursement claim checklist. Mark items and record status yourself. Download the claim summary.
8. Review expense charts, exports and reminders. Delete documents or the account when finished.

## Product boundaries

SehatSathi does not submit claims, approve coverage or diagnose conditions. Suggested checklist items are not universal insurer requirements. An unusual charge or repeated line is a prompt for clarification, not evidence of fraud.

## Repository map

| Path | Purpose |
| --- | --- |
| app/ | API, UI, processing, retrieval and storage |
| data/synthetic/ | Bundled example records |
| tests/ | API, integration and interface tests |
| evals/ | Synthetic rule evaluation fixtures |
| infra/aws/ | Unprovisioned AWS template |
| docs/ | Design, security and operating guides |
| scripts/ | Local launcher and blueprint generator |

## Work remaining before real use

Complete independent security and privacy review, threat modelling, retention and backup operations, accessibility testing, and realistic OCR evaluation. Establish a lawful processing basis and operational incident response. Review the limits in PRODUCTION_READINESS.md.
