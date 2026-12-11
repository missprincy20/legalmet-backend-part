# LegalMet AI — System Architecture

**Document status:** Baseline architecture specification  
**Architecture style:** Modular Monolith + API-First + Asynchronous Workers  
**Backend:** Python 3.12+ / FastAPI  
**API prefix:** `/api/v1`

## 1. Purpose and scope

LegalMet AI is an inspection-support platform for authorized personnel who inspect packaged commodities against applicable Legal Metrology requirements. The system supports officer accounts, inspection records, product-image capture, OCR-assisted declaration extraction, rule-based compliance checks, evidence management, reports, dashboards and audit trails.

The system is decision-support software. OCR and AI outputs are suggestions and must be reviewable by an authorized officer. The platform must not represent an automated result as a legally conclusive enforcement decision.

## 2. Architecture decisions

1. Use a **modular monolith** initially: one deployable FastAPI application with isolated business modules.
2. Use **API-first contracts** so the React web client and a future mobile client use the same versioned REST API.
3. Keep business rules in services/domain logic, not in route handlers.
4. Use PostgreSQL as the source of truth for transactional data.
5. Store images and generated PDFs in private object storage; store object keys and metadata in PostgreSQL.
6. Run long-running OCR, compliance orchestration and PDF generation as background jobs using Celery and Redis.
7. Keep legal rules versioned and traceable to an authoritative source and effective period.
8. Keep AI explanations separate from deterministic rule evaluation.
9. Use Alembic for all schema changes.
10. Preserve an auditable history of inspection state changes and officer actions.

## 3. High-level components

```text
React + Vite Web Client             Future Android / iOS Client
             |                                  |
             +----------- HTTPS ----------------+
                              |
                     FastAPI /api/v1
                              |
       +----------------------+----------------------+
       |                      |                      |
  Auth & Users          Inspection Module       OCR Module
       |                      |                      |
       +----------------------+----------------------+
                              |
                  Compliance / Rules Module
                              |
                 Evidence & Reports Modules
                              |
          +-------------------+-------------------+
          |                   |                   |
      PostgreSQL         Object Storage       Redis / Celery
      transactional      images and PDFs      background jobs
      records
                              |
                     Logs / Metrics / Alerts
```

## 4. Repository structure

The following structure is the agreed project layout. Keep module names and ownership stable. Add files inside the assigned module rather than creating parallel architectures.

```text
legalmet-ai/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── hooks/
│   │   ├── context/
│   │   ├── services/
│   │   │   ├── api.js
│   │   │   ├── auth.service.js
│   │   │   ├── inspection.service.js
│   │   │   ├── dashboard.service.js
│   │   │   └── report.service.js
│   │   └── utils/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── router.py
│   │   │   └── dependencies.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   ├── permissions.py
│   │   │   ├── exceptions.py
│   │   │   ├── logging.py
│   │   │   └── middleware.py
│   │   ├── db/
│   │   │   ├── session.py
│   │   │   ├── base.py
│   │   │   └── init_db.py
│   │   ├── modules/
│   │   │   ├── auth/
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   ├── service.py
│   │   │   │   └── dependencies.py
│   │   │   ├── users/
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   └── service.py
│   │   │   ├── dashboard/
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   └── service.py
│   │   │   ├── inspections/
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   └── service.py
│   │   │   ├── ocr/
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   ├── service.py
│   │   │   │   ├── extractor.py
│   │   │   │   ├── preprocessing.py
│   │   │   │   └── field_parser.py
│   │   │   ├── compliance/
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   ├── service.py
│   │   │   │   ├── engine.py
│   │   │   │   ├── rule_loader.py
│   │   │   │   └── ai_explainer.py
│   │   │   ├── evidence/
│   │   │   │   ├── models.py
│   │   │   │   ├── schemas.py
│   │   │   │   ├── router.py
│   │   │   │   └── service.py
│   │   │   └── reports/
│   │   │       ├── schemas.py
│   │   │       ├── router.py
│   │   │       ├── service.py
│   │   │       └── pdf_generator.py
│   │   ├── shared/
│   │   │   ├── storage.py
│   │   │   ├── pagination.py
│   │   │   ├── validators.py
│   │   │   ├── responses.py
│   │   │   └── constants.py
│   │   └── workers/
│   │       ├── celery_app.py
│   │       └── tasks.py
│   ├── migrations/
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   ├── scripts/
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── Dockerfile
│   └── .env.example
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── API_CONTRACT.md
│   ├── OCR_FORMAT.md
│   └── COMPLIANCE_RULES.md
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 5. Module ownership

| Owner | Owned paths | Responsibilities |
|---|---|---|
| Member 1 | `app/core/`, `app/db/`, `app/api/`, `modules/auth/`, `modules/users/`, `modules/dashboard/`, `modules/inspections/` | Platform foundation, database, auth, RBAC, user/profile, inspection lifecycle, dashboard, activity log |
| Member 2 | `modules/ocr/`, storage integration with shared interface | Upload validation, image processing, OCR, field parsing, confidence, OCR tests |
| Member 3 | `modules/compliance/` | Rule catalogue, versioning, applicability, deterministic checks, findings, AI explanations |
| Member 4 | `modules/evidence/`, `modules/reports/`, `frontend/src/services/`, frontend integration | Evidence metadata, PDF generation, API client and UI integration, end-to-end testing |

### Shared-file ownership

- Member 1 owns `main.py`, `api/router.py`, `db/base.py`, `db/session.py`, `core/config.py` and dependency wiring.
- Members 2–4 expose an `APIRouter` from their module `router.py`. Member 1 registers these routers in the central API router after the contract is agreed.
- Shared utilities must be discussed before modification. Avoid duplicate storage clients, response envelopes, authentication dependencies or database session implementations.
- Each member owns tests for their module. Cross-module tests are jointly maintained.

## 6. Inspection processing lifecycle

An inspection is created first and receives a stable UUID. Images are then attached to it. OCR and compliance jobs are asynchronous.

Suggested lifecycle:

```text
DRAFT
  -> SUBMITTED
  -> OCR_QUEUED
  -> OCR_PROCESSING
  -> OCR_REVIEW_REQUIRED or OCR_COMPLETED
  -> COMPLIANCE_QUEUED
  -> COMPLIANCE_PROCESSING
  -> REVIEW_REQUIRED or COMPLETED
```

Any processing stage may transition to `FAILED` with a machine-readable error code. Retry must be explicit and idempotent. A completed inspection may be reopened only by an authorized role with a recorded reason and audit event.

Do not use a single status field to represent every sub-process. Persist separate `inspection_status`, `ocr_status` and `compliance_status`.

## 7. Background processing

Use Celery workers with Redis as broker/result backend (or another explicitly approved broker). API requests should enqueue work and return `202 Accepted` with a job/inspection identifier.

Tasks should:
- be idempotent;
- have bounded retries and exponential backoff;
- record start/end timestamps and failure codes;
- avoid logging access tokens, raw sensitive data or full uploaded documents;
- update the relevant process status transactionally;
- use an outbox or equivalent reliable dispatch pattern if job enqueueing and DB commits must not diverge.

Suggested queues: `ocr`, `compliance`, `reports`. Separate worker concurrency limits can prevent OCR jobs from starving report generation.

## 8. Security and privacy baseline

- Enforce HTTPS outside local development.
- Hash passwords using Argon2id; never store plaintext passwords.
- Use short-lived access tokens and rotating, revocable refresh tokens.
- Apply RBAC and verify record ownership/department scope on every protected operation.
- Store uploads in private buckets; use short-lived signed URLs for authorized access.
- Validate extension, MIME type and file signature; enforce file-size and image-dimension limits.
- Generate server-side object keys; never trust client filenames as storage paths.
- Add rate limits to login, upload and expensive processing endpoints.
- Keep secrets in environment/secret management, never in Git.
- Use structured logs with request IDs; redact credentials and personal data.
- Define retention, deletion, legal hold and backup policies before production launch.
- Apply database least-privilege credentials and encrypted backups.
- Protect against CSRF if cookie-based auth is used; use secure, HttpOnly, SameSite cookies.

## 9. API and error conventions

- Base path: `/api/v1`.
- JSON uses `snake_case`; timestamps are ISO 8601 UTC.
- IDs are UUIDs.
- List endpoints use cursor or offset pagination consistently; initial baseline: `page`, `page_size`, maximum `page_size=100`.
- Return consistent success/error envelopes as specified in `API_CONTRACT.md`.
- Use standard HTTP status codes and stable machine-readable error codes.
- Publish OpenAPI docs in development/staging. Restrict or disable public docs in production as appropriate.

## 10. Observability and operations

Production deployment should include:
- application logs with request and correlation IDs;
- metrics for request latency, error rates, queue depth, worker failures and OCR duration;
- health and readiness checks;
- alerting for repeated failures, queue backlog, storage/database availability;
- database backup and restore drills;
- dependency and container image scanning;
- CI checks for linting, typing, unit tests, migrations and security checks.

## 11. Environments and deployment

Maintain separate `local`, `test`, `staging` and `production` configurations. Never use production credentials or real personal data in local development. Use Docker Compose for local dependencies and a production deployment platform that supports persistent PostgreSQL, Redis, private object storage, TLS and worker processes.

## 12. Scaling path

Start with the modular monolith. Extract OCR or report processing into separate services only when measured load, independent scaling, deployment needs or team ownership justify the operational cost. Keep module boundaries and API contracts stable so extraction remains possible.

## 13. Definition of done

A module is complete only when:
- its API and data contracts are documented;
- authorization and validation are implemented;
- unit and integration tests pass;
- migrations are reviewed where applicable;
- logs and failure states are handled;
- no secrets are committed;
- the module is integrated through a reviewed pull request.
