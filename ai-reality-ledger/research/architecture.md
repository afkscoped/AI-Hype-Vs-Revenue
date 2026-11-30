# Architecture

```mermaid
flowchart LR
  A[Official dated disclosure excerpts] --> B[Source references and quote offsets]
  B --> C[Rule extraction and disclosure rubrics]
  B --> D[As-of evidence retrieval]
  C --> D
  D --> E[Consistency checks and lifecycle]
  E --> G[Temporal graph]
  M[Equity and benchmark prices] --> F[Calendar and OLS event study]
  C --> F
  G --> S[Sealed research snapshot]
  F --> S
  E --> S
  S --> API[FastAPI]
  API --> U[Next.js with ECharts and Cytoscape]
  R[SQLite review records] <--> API
```

Corporate features are built first from publication-time excerpts. They are joined to stock-market outputs by event ID. Follow-up results are separate retrospective fields. The deterministic CPU path normalizes excerpts, extracts financial units and modalities, and ranks filtered claims with BM25, character TF–IDF cosine and curated initiative link features. Model, configuration, input and output hashes are recorded for each sealed run.

The stored corporate graph consists of issuer, release, initiative, partner and claim nodes. Evidence relationships carry dates and assessment states. Raw historical prices live in a local ignored cache. Frozen derived tables use JSON, CSV and Parquet. SQL-backed storage currently holds only local annotations. The API reads a sealed immutable snapshot and serves named exports. The same reviewer can update their pending annotation for a claim without altering research results.

## API paths

| Resource | Operation |
|---|---|
| `GET /health` | Service and snapshot readiness |
| `GET /api/companies` | Issuer and sector list |
| `GET /api/announcements` | Search, ticker and taxonomy filters |
| `GET /api/announcements/{id}` | Source metadata, claims, scores, lifecycles and individual market observations |
| `GET /api/claims/{id}/evidence` | As-of retrieval with ex-ante and ex-post modes |
| `GET /api/graph` | Issuer and date-filtered nodes and links |
| `GET /api/finance` | Return paths, descriptive statistics and sensitivity |
| `GET /api/observatory` | Claim coverage and retrospective progress beside disclosure-day features and returns |
| `GET /api/benchmarks` | Provisional scores and ranked case records |
| `POST /api/analyze` | Session-only text, HTML or text-layer PDF imports |
| `GET /api/annotations`, `POST /api/annotations` | Local review submissions |
| `GET /api/exports`, `GET /api/exports/{name}` | Allowlisted results and figures |
| `GET /api/research`, `GET /api/research/{name}` | Protocol, codebook, literature and manuscript files |

The environment template describes server settings. OpenAPI is available at `/docs`. The native and container commands bind published frontend and API ports to localhost.
