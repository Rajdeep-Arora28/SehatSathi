# Initial architecture

```mermaid
flowchart LR
  User[User] --> UI[Streamlit UI]
  UI --> API[FastAPI]
  API --> Parse[Deterministic bill parser]
  API --> Retrieve[Keyword policy clause retrieval]
  UI --> Review[Human review and correction]
  Review --> Export[User-requested CSV export]
```

Current demo is local and uses pasted text plus synthetic policy clauses. It has no authentication, upload storage, OCR, LLM, persistent database, external integration, or cloud deployment. The parser and keyword retriever are replaceable MVP adapters, not production healthcare AI.

## Planned trust boundaries

- Treat uploaded documents as untrusted input.
- Scope document retrieval by authenticated user once auth and storage are added.
- Keep raw health and policy text out of logs.
- Require user review before any export or external action.
- Show source page/section and uncertainty; never claim coverage or reimbursement outcome.

