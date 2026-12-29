# WiseFlow

WiseFlow is a local-first, transparent multimodal document RAG platform for legal-document research.

## Current status

This repository currently contains the monorepo foundation:

- Next.js and TypeScript web workspace
- FastAPI API with `/api/v1/health` and `/api/v1/ready`
- Typed environment settings
- PostgreSQL, Redis, Qdrant, and MinIO Compose services
- Infrastructure client factories
- Alembic migration setup
- Initial relational catalog models and workspace-scoped persistence service
- Local email/password registration and HS256 sign-in
- Workspace membership authorization and protected document APIs
- Python and frontend test/lint/type-check commands

Document ingestion, retrieval, chat, and evaluation workflows are planned and not implemented yet.
Phase 3 now provides the initial relational catalog schema and workspace-scoped
document repository/service boundary. Migration is applied to the
configured Neon database.

## Project layout

```text
wiseflow/
├── apps/web/         Next.js web application
├── backend/api/      FastAPI application and API tests
├── backend/worker/   Planned background worker
├── packages/         Planned shared parser, provider, and RAG modules
├── evaluation/       Planned datasets, metrics, and reports
├── infrastructure/   Planned deployment and operations assets
├── tests/            Planned cross-component and security tests
├── docs/             Product and implementation documentation
├── docker-compose.yml
├── .env.example
├── package.json
└── pyproject.toml
```

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer
- npm 10 or newer
- Docker with Docker Compose (only for local infrastructure)

## Local setup

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
npm install
docker compose up -d postgres redis qdrant minio
```

## Cloud-backed development

The API can use managed services instead of starting infrastructure containers:

- Neon for PostgreSQL
- Upstash for Redis
- Qdrant Cloud for vector search
- Backblaze B2 for private object storage
- Gemini configuration for the planned LLM integration

Create the databases, Qdrant cluster, and private B2 bucket in their provider
dashboards. Copy `.env.cloud.example` to `.env` on a fresh checkout, then replace all
placeholder values with the connection details from those dashboards. If `.env` already
exists, merge the cloud values into it rather than overwriting it. Keep `.env` private
and never commit real credentials.

Use Neon's PostgreSQL connection string with SSL enabled, changing its scheme to
`postgresql+psycopg://` for this project's driver; use Upstash's TLS connection URL
(`rediss://`), the exact Qdrant Cloud cluster URL and API key, and B2's S3 endpoint,
region, bucket, and application key. Start the API and web app as usual; no Docker
services are needed when all four managed service URLs are configured.

Backblaze states that B2 signup does not require a credit card. Review
[B2 pricing](https://www.backblaze.com/cloud-storage/pricing) and each provider's current
terms before uploading data. WiseFlow is intended for legal documents, so do not submit
confidential documents to Gemini or any other hosted model until you have reviewed its
data-use and privacy terms. The Gemini API adapter and document-generation features are
not implemented yet.

## Run

```powershell
uvicorn backend.api.app.main:app --reload --host 127.0.0.1 --port 8000
npm run dev:web
```

The API uses `http://127.0.0.1:8000`; the web app uses `http://localhost:3000`.

## Environment variables

Copy `.env.example` for local services or use `.env.cloud.example` for managed services.
The relevant variables are:

| Variable | Purpose |
|---|---|
| `APP_ENV`, `APP_NAME`, `DEBUG` | Application metadata and runtime mode |
| `API_HOST`, `API_PORT`, `CORS_ORIGINS` | API binding and browser access |
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection (local or Neon) |
| `REDIS_URL` | Redis queue/cache connection (local or Upstash) |
| `QDRANT_URL`, `QDRANT_API_KEY` | Qdrant connection (local or Qdrant Cloud) |
| `S3_ENDPOINT_URL`, `S3_REGION`, `S3_BUCKET_NAME` | Object storage connection (local or B2) |
| `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | Object storage credentials |
| `NEXT_PUBLIC_API_BASE_URL` | Browser-visible API base URL |
| `DATABASE_URL_UNPOOLED` | Optional direct Neon PostgreSQL URL for migrations or operations that do not need pooling |
| `AUTH_JWT_SECRET` | Backend-only random secret (at least 32 bytes) used to verify HS256 tokens |
| `AUTH_JWT_ISSUER` | Expected JWT issuer claim |
| `AUTH_JWT_AUDIENCE` | Expected JWT audience claim |
| `AUTH_JWT_ACCESS_TOKEN_MINUTES` | Bearer-token lifetime (default 60 minutes) |

Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
The local API issues HS256 tokens using `AUTH_JWT_ISSUER` and `AUTH_JWT_AUDIENCE`;
keep the signing secret backend-only. Register at `/api/v1/auth/register` and log in
at `/api/v1/auth/login`. Access tokens are held in browser memory and expire; the
current UI requires sign-in again after a refresh. External providers using a
different signing algorithm require a separate verifier integration.

Run `python -m alembic -c backend/api/alembic.ini upgrade head` before starting the
API on a database that has not applied the Phase 4 migrations. Review the migration
target and backup policy before changing a shared database.

LLM and embedding configuration:

- `LLM_PROVIDER`
- `GEMINI_API_KEY`, `GEMINI_MODEL`
- `GROQ_API_KEY`, `GROQ_MODEL`
- `OLLAMA_BASE_URL`, `OLLAMA_MODEL`
- `EMBEDDING_MODEL`, `EMBEDDING_REVISION`, `EMBEDDING_DIMENSIONS`

Never commit `.env` or real credentials.

## Neon tooling

The root JavaScript dependencies include `@neon/config` and `@neon/env`, and
[`neon.ts`](neon.ts) defines the repository's Neon configuration. Neon CLI tooling may
also populate branch metadata such as `NEON_BRANCH`, `NEON_BRANCH_ID`, and
`NEON_FUNCTION_HOST_SUFFIX`; these are ignored by the Python settings model unless an
application explicitly reads them. Keep `DATABASE_URL_UNPOOLED` and any Neon metadata
out of source control when they contain environment-specific values.

## Verification

```powershell
npm run test:python
npm run lint:python
npm run format:python
npm run typecheck:python
npm run lint:web
npm run typecheck:web
npm run build:web
```

## Phase 0 baseline

The repository baseline and hardware constraints are recorded in
[`docs/decisions/0001-baseline.md`](docs/decisions/0001-baseline.md).

Baseline notes:

- Python is 3.13.7, with Node.js 22.23.1 and npm 10.9.8.
- Docker 29.10.1 and Docker Compose 5.8.1 are installed, but Docker Desktop was not
  running during baseline verification.
- The development machine has 6 GB RAM, AMD Radeon integrated graphics, and no NVIDIA
  GPU detected. Run Docker services and local AI workloads conservatively.
- Keep at least one workspace free on C:; Docker and local model caches can consume
  substantial disk space.
- The Python tests and Ruff lint pass; formatting and mypy need baseline follow-up.
- The Next.js production build and post-build TypeScript check pass. The web ESLint
  command currently scans generated `.next` output and needs a Phase 1 ignore update.

## Phase 2 local infrastructure (optional)

Start the local persistence and queue services:

```powershell
docker compose up -d postgres redis qdrant
docker compose ps
```

PostgreSQL, Redis, and Qdrant use named Docker volumes. Data remains after a normal
container restart. Stop services with `docker compose stop postgres redis qdrant`.
Do not use `docker compose down -v` unless all local development data is intentionally
to be destroyed.

The API readiness endpoint can verify all configured dependencies:

```powershell
curl http://127.0.0.1:8000/api/v1/ready
```

## Phase 3 database schema

The initial migration creates the account, workspace-membership, document, and
document-version tables. Apply or roll back one migration from the repository
root with:

```powershell
python -m alembic -c backend/api/alembic.ini upgrade head
python -m alembic -c backend/api/alembic.ini downgrade -1
```

Alembic prefers `DATABASE_URL_UNPOOLED` for migrations when configured; the API keeps
using `DATABASE_URL`. Set these in the ignored `.env` file. Migration `20261228_0002`
has been applied to the configured Neon branch and verified against its schema. The
migration also passed empty-database upgrade, schema-parity, and rollback tests on
SQLite. Review the selected Neon branch and take any required backup before applying
future schema changes to a shared database. Vector collection setup and object upload
operations are deferred to their respective roadmap phases.
