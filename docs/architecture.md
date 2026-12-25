# Architecture

## Public website

The Docker build compiles the React interface in a Node stage. A non-root Python process serves the resulting assets and the cookie API from one origin. The browser loads PDF.js and the English OCR worker on demand. A personal document follows this path.

~~~mermaid
flowchart LR
  File[PDF, image or text] --> Reader[Browser document reader]
  Reader --> Review[Editable bill and policy text]
  Review --> Claims[Comparison and checklist]
  Claims --> Export[CSV and browser printing]
  Review --> Tab[Guest tab storage]
  Review --> Local[Signed-in encrypted IndexedDB]
  Local -. account key .-> Web[FastAPI]
  Samples[Signed-in fictional records] --> Web
  Web --> DB[(PostgreSQL or local SQLite)]
~~~

The guest flow needs no account. Switching to the fictional workspace changes the data source. Signed-in sample actions use the existing API functions, including page references, claims and server-generated reports. A database connection failure disables account endpoints while leaving guest tools available. See [security](SECURITY.md) for storage limitations.

## Classic local development interface

SehatSathi retains the Streamlit and FastAPI architecture. The browser talks to Streamlit; the Streamlit server calls the API using a bearer token kept in its session state. The API enforces ownership on workspace operations.

~~~mermaid
flowchart LR
  Browser --> UI[Streamlit server]
  UI --> API[FastAPI]
  API --> DB[(SQLite or PostgreSQL)]
  API --> Queue[Durable document jobs]
  Queue --> Worker[Worker thread]
  Worker --> OCR[Isolated OCR subprocess]
  Worker --> DB
  API --> Index[Page aware policy index]
  Index --> DB
  API --> Assistant[Grounded assistant]
  Assistant --> Index
  Assistant -. explicit consent .-> Provider[Optional OpenAI API]
  API -. configured verification or recovery .-> SMTP[SMTP with TLS]
~~~

## Components

- app/views/ contains the interface; app/client.py makes server side API calls.
- app/api.py owns existing authentication, documents and reviews. Feature routers live in *_api.py.
- app/jobs.py leases durable jobs; app/ocr_runner.py isolates parsing and OCR in a subprocess with a timeout. Originals are private database blobs.
- app/retrieval.py stores page linked chunks and sparse hashed word vectors. This is lexical vector search, not a semantic embedding model.
- app/assistant.py assembles scoped evidence, validates model citations and persists conversations. External AI is off by default.
- app/product.py, app/comparison.py and app/bill_checks.py implement claims, deterministic comparisons and arithmetic checks.
- app/store.py adapts SQLite and PostgreSQL; app/migrations.py applies additive, versioned migrations under a database lock.

## Runtime boundaries

Local Compose runs the UI and API in separate containers. The combined image runs both processes behind the UI port on Render and in the AWS template. The API listens on loopback in the combined deployment. A single API process runs one job worker; multiple processes can lease different jobs. PostgreSQL is required in hosted mode.

The AWS template uses a load balancer, one Fargate task, private RDS and Secrets Manager. It is configuration, not a deployed environment. See the deployment guide for network and cost requirements.

## Limits

Streamlit session state is tied to its browser connection; a page refresh can require signing in again. The server session expires after 12 hours. OCR results and extraction corrections require human review. The current index does not provide semantic embeddings, and the local assistant quotes excerpts. An optional model can explain those excerpts.
