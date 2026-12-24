# AI and document pipeline

## Processing

The API validates extension, file signature and size, stores the original under the authenticated owner, and queues a job. A worker leases the job and runs extraction in a subprocess with a 150 second timeout. Text PDFs use pypdf; scanned pages use PDFium and local RapidOCR. Images are checked for pixel limits. A failed job can be retried. Expired leases are reclaimed up to three attempts.

The bundled OCR models ship with the pinned RapidOCR package. OCR runs locally. The worker detects explicitly labelled fields and bill lines; missing values stay unknown. Users verify or correct fields. An edited value loses its original page attribution and is marked as a user entry. OCR accuracy varies by layout and language; Hindi OCR quality has not been validated.

## Bill intelligence

Rules categorize lines and flag exact repeated descriptions and amounts. Consistency checks compare only stated subtotal, tax, discount, total, paid and outstanding values. Missing inputs remain unknown. A large share of a bill prompts review without any market price claim.

## Policy retrieval

Policy text is split into page linked chunks. A 512 dimensional signed word hashing vector and simple English/Hindi concept aliases support local cosine search. This is lexical retrieval; it can miss paraphrases and does not establish eligibility. Source excerpts are preserved. Policy matches do not prove coverage.

For optional semantic retrieval, install requirements-semantic.txt and place a reviewed Sentence Transformers model in a local directory. Set SEHATSAATHI_EMBEDDING_PATH to that directory and SEHATSAATHI_EMBEDDING_VERSION to a unique immutable model revision. Set query and passage prefixes if the model requires them. Model loading is local only, with remote code disabled. Normalized vectors are cached by model version in the database and combined with lexical scores. The first query builds the cache; this may be slow. Model files and quality must be reviewed separately. A configured but unavailable model returns an error.

## Optional external explanations

Set SEHATSAATHI_ENABLE_EXTERNAL_AI=true, OPENAI_API_KEY and SEHATSAATHI_OPENAI_MODEL only after reviewing data handling and cost. A user must consent for each request. The request sends the question, limited excerpts and any recent question used for follow-up retrieval to OpenAI. The API sets store=false; provider retention and contractual terms still need review.

The versioned prompt treats evidence as untrusted, requests structured JSON and forbids diagnoses and coverage guarantees. Citation IDs are checked against retrieved sources. Responses can still be wrong; users must inspect sources. Failed requests fall back to local excerpts with a warning. No automatic retry is made. Daily per-user and global request limits plus a 700 output token cap constrain usage, not monetary cost. See https://platform.openai.com/pricing/.

## Conditional estimates

The user selects eligible lines, confirms the calculation order, and enters the applicable remaining deductible and limit. A verified co-payment percentage must retain a source page. The deterministic calculation applies deductible, then co-payment, then the remaining limit. Other policy conditions are not inferred. The insurer makes the final decision.
