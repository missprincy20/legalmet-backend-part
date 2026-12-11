# LegalMet AI — Database Schema

**Database:** PostgreSQL  
**ORM:** SQLAlchemy 2.x  
**Migrations:** Alembic  
**Primary key convention:** UUID  
**Timestamp convention:** `TIMESTAMPTZ`, stored in UTC

## 1. Design principles

1. PostgreSQL is the source of truth for transactional application data.
2. Binary images and PDFs live in private object storage, not in database columns.
3. All business tables use UUID primary keys unless a justified external identifier is needed.
4. Mutable records include `created_at` and `updated_at`.
5. User-created records include `created_by` where applicable.
6. Inspection results retain the exact rule-version references used during evaluation.
7. Do not hard-delete inspection records, evidence or audit events through normal application flows. Use controlled archival/retention procedures.
8. Use database constraints for invariants that must hold regardless of application code.

## 2. Entity relationship overview

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : assigned
    USERS ||--o{ INSPECTIONS : conducts
    USERS ||--o{ ACTIVITY_LOGS : generates
    INSPECTIONS ||--o| PRODUCTS : describes
    INSPECTIONS ||--o{ INSPECTION_IMAGES : has
    INSPECTIONS ||--o{ OCR_RESULTS : produces
    INSPECTIONS ||--o{ COMPLIANCE_RESULTS : evaluates
    COMPLIANCE_RESULTS ||--o{ COMPLIANCE_FINDINGS : contains
    LEGAL_RULES ||--o{ RULE_VERSIONS : has
    RULE_VERSIONS ||--o{ COMPLIANCE_FINDINGS : referenced_by
    INSPECTIONS ||--o{ EVIDENCE : stores
    INSPECTIONS ||--o{ REPORTS : generates
    USERS ||--o{ REFRESH_TOKENS : owns
```

## 3. Tables

The following is the logical schema. Exact SQLAlchemy types, naming and constraints must be implemented through Alembic migrations. Fields marked nullable are optional; all other fields are required unless a default is specified.

### 3.1 `users` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `email` | CITEXT or VARCHAR(320) | unique, normalized lowercase |
| `password_hash` | VARCHAR(255) | Argon2id hash; never plaintext |
| `full_name` | VARCHAR(160) | required |
| `employee_code` | VARCHAR(80) | nullable; unique when present |
| `phone` | VARCHAR(32) | nullable |
| `department` | VARCHAR(160) | nullable |
| `designation` | VARCHAR(120) | nullable |
| `is_active` | BOOLEAN | default true |
| `is_verified` | BOOLEAN | default false or controlled by invitation workflow |
| `created_at` | TIMESTAMPTZ | default now |
| `updated_at` | TIMESTAMPTZ | default now |
| `last_login_at` | TIMESTAMPTZ | nullable |
| `deleted_at` | TIMESTAMPTZ | nullable; soft deletion |

Do not allow unrestricted public officer self-registration in production unless the organization explicitly approves it. Prefer invitation or admin provisioning.

### 3.2 `roles` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `name` | VARCHAR(40) | unique: `ADMIN`, `OFFICER`, `SUPERVISOR` |
| `description` | TEXT | nullable |
| `created_at` | TIMESTAMPTZ | default now |

### 3.3 `user_roles` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `user_id` | UUID | FK users.id |
| `role_id` | UUID | FK roles.id |
| `assigned_by` | UUID | FK users.id, nullable for system seed |
| `assigned_at` | TIMESTAMPTZ | default now |

Composite primary key: (`user_id`, `role_id`).

### 3.4 `refresh_tokens` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | FK users.id |
| `token_hash` | VARCHAR(255) | unique hash; never store raw token |
| `family_id` | UUID | token rotation family |
| `expires_at` | TIMESTAMPTZ | required |
| `revoked_at` | TIMESTAMPTZ | nullable |
| `replaced_by_id` | UUID | self-FK, nullable |
| `created_at` | TIMESTAMPTZ | default now |
| `created_ip` | INET | nullable; collect only if policy permits |

### 3.5 `inspections` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_number` | VARCHAR(40) | unique human-readable reference |
| `created_by` | UUID | FK users.id |
| `assigned_to` | UUID | FK users.id, nullable |
| `status` | VARCHAR(32) | inspection lifecycle status |
| `ocr_status` | VARCHAR(32) | independent OCR state |
| `compliance_status` | VARCHAR(32) | independent compliance state |
| `location_name` | VARCHAR(200) | nullable |
| `location_address` | TEXT | nullable; consider data minimization |
| `inspection_date` | TIMESTAMPTZ | nullable until submitted |
| `submitted_at` | TIMESTAMPTZ | nullable |
| `completed_at` | TIMESTAMPTZ | nullable |
| `reviewed_by` | UUID | FK users.id, nullable |
| `reviewed_at` | TIMESTAMPTZ | nullable |
| `review_notes` | TEXT | nullable |
| `failure_code` | VARCHAR(80) | nullable |
| `failure_message` | TEXT | nullable; sanitized |
| `created_at` | TIMESTAMPTZ | default now |
| `updated_at` | TIMESTAMPTZ | default now |
| `archived_at` | TIMESTAMPTZ | nullable |

Indexes: (`created_by`, `created_at`), (`status`, `created_at`), (`assigned_to`, `status`).

### 3.6 `products` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_id` | UUID | FK inspections.id, unique for one primary product per inspection |
| `product_name` | VARCHAR(300) | nullable until confirmed |
| `brand_name` | VARCHAR(200) | nullable |
| `category_code` | VARCHAR(80) | nullable |
| `manufacturer_name` | TEXT | nullable |
| `packer_name` | TEXT | nullable |
| `importer_name` | TEXT | nullable |
| `net_quantity_value` | NUMERIC(14,4) | nullable |
| `net_quantity_unit` | VARCHAR(32) | nullable |
| `mrp_amount` | NUMERIC(14,2) | nullable |
| `currency` | CHAR(3) | default INR |
| `manufacture_date_text` | VARCHAR(80) | nullable; preserve OCR text |
| `best_before_text` | VARCHAR(120) | nullable |
| `expiry_date_text` | VARCHAR(80) | nullable |
| `consumer_care_text` | TEXT | nullable |
| `unit_sale_price_text` | VARCHAR(160) | nullable |
| `raw_fields_json` | JSONB | nullable; parsed field payload |
| `reviewed_by` | UUID | FK users.id, nullable |
| `reviewed_at` | TIMESTAMPTZ | nullable |
| `created_at` | TIMESTAMPTZ | default now |
| `updated_at` | TIMESTAMPTZ | default now |

Keep original OCR strings separately from normalized values. Do not silently coerce ambiguous quantities or dates.

### 3.7 `inspection_images` — Member 2

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_id` | UUID | FK inspections.id |
| `uploaded_by` | UUID | FK users.id |
| `object_key` | TEXT | private storage key |
| `original_filename` | VARCHAR(255) | sanitized display name only |
| `mime_type` | VARCHAR(100) | validated actual MIME |
| `file_size_bytes` | BIGINT | positive and bounded |
| `sha256` | CHAR(64) | integrity/deduplication aid |
| `image_role` | VARCHAR(40) | e.g. FRONT_LABEL, BACK_LABEL, OTHER |
| `width_px` | INTEGER | nullable |
| `height_px` | INTEGER | nullable |
| `upload_status` | VARCHAR(24) | UPLOADED, REJECTED, DELETED |
| `created_at` | TIMESTAMPTZ | default now |

### 3.8 `ocr_results` — Member 2

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_id` | UUID | FK inspections.id |
| `image_id` | UUID | FK inspection_images.id |
| `engine_name` | VARCHAR(80) | e.g. TESSERACT, EASYOCR |
| `engine_version` | VARCHAR(80) | nullable |
| `language_codes` | JSONB | language list |
| `raw_text` | TEXT | extracted OCR text |
| `fields_json` | JSONB | conforms to OCR_FORMAT.md |
| `overall_confidence` | NUMERIC(5,4) | 0–1, nullable |
| `processing_status` | VARCHAR(24) | QUEUED, PROCESSING, COMPLETED, FAILED |
| `error_code` | VARCHAR(80) | nullable |
| `processed_at` | TIMESTAMPTZ | nullable |
| `created_at` | TIMESTAMPTZ | default now |

### 3.9 `legal_rules` — Member 3

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `rule_code` | VARCHAR(100) | unique stable identifier |
| `title` | VARCHAR(300) | required |
| `description` | TEXT | required |
| `legal_instrument` | VARCHAR(300) | Act / Rules / amendment reference |
| `source_url` | TEXT | official source URL |
| `jurisdiction` | VARCHAR(80) | default INDIA |
| `category_codes` | JSONB | applicability categories |
| `is_active` | BOOLEAN | default true |
| `created_at` | TIMESTAMPTZ | default now |
| `updated_at` | TIMESTAMPTZ | default now |

### 3.10 `rule_versions` — Member 3

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `rule_id` | UUID | FK legal_rules.id |
| `version_number` | INTEGER | positive |
| `effective_from` | DATE | required |
| `effective_to` | DATE | nullable; exclusive end-date convention |
| `rule_text` | TEXT | reviewed legal text/summary |
| `validation_key` | VARCHAR(100) | deterministic check identifier |
| `parameters_json` | JSONB | structured parameters |
| `applicability_json` | JSONB | package/category/quantity conditions |
| `exemptions_json` | JSONB | explicit exemption conditions |
| `source_reference` | TEXT | section/rule/notification reference |
| `verified_by` | UUID | FK users.id, nullable |
| `verified_at` | TIMESTAMPTZ | nullable |
| `created_at` | TIMESTAMPTZ | default now |

Unique constraint: (`rule_id`, `version_number`). A published version should be immutable; corrections create a new version.

### 3.11 `compliance_results` — Member 3

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_id` | UUID | FK inspections.id |
| `product_id` | UUID | FK products.id, nullable |
| `engine_version` | VARCHAR(80) | compliance engine version |
| `ruleset_snapshot` | JSONB | exact applied rule-version IDs |
| `status` | VARCHAR(32) | COMPLIANT, NON_COMPLIANT, REVIEW_REQUIRED, INSUFFICIENT_DATA |
| `score` | NUMERIC(5,2) | nullable; 0–100 only if scoring policy approved |
| `summary` | TEXT | concise result |
| `evaluated_at` | TIMESTAMPTZ | required |
| `created_at` | TIMESTAMPTZ | default now |

### 3.12 `compliance_findings` — Member 3

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `compliance_result_id` | UUID | FK compliance_results.id |
| `rule_version_id` | UUID | FK rule_versions.id, nullable for non-rule observations |
| `field_key` | VARCHAR(100) | normalized field identifier |
| `status` | VARCHAR(24) | PASS, FAIL, REVIEW, NOT_APPLICABLE, NOT_VERIFIABLE |
| `observed_value` | TEXT | nullable |
| `expected_condition` | TEXT | nullable |
| `explanation` | TEXT | deterministic explanation |
| `source_evidence_id` | UUID | FK evidence.id, nullable |
| `created_at` | TIMESTAMPTZ | default now |

### 3.13 `evidence` — Member 4

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_id` | UUID | FK inspections.id |
| `image_id` | UUID | FK inspection_images.id, nullable |
| `finding_id` | UUID | FK compliance_findings.id, nullable |
| `evidence_type` | VARCHAR(40) | IMAGE, OCR_EXCERPT, OFFICER_NOTE, DOCUMENT |
| `object_key` | TEXT | nullable; private storage object |
| `text_content` | TEXT | nullable; redact where required |
| `description` | TEXT | nullable |
| `captured_at` | TIMESTAMPTZ | nullable |
| `uploaded_by` | UUID | FK users.id |
| `created_at` | TIMESTAMPTZ | default now |

### 3.14 `reports` — Member 4

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `inspection_id` | UUID | FK inspections.id |
| `report_number` | VARCHAR(80) | unique |
| `object_key` | TEXT | private PDF storage key |
| `report_version` | INTEGER | positive |
| `generated_by` | UUID | FK users.id |
| `generated_at` | TIMESTAMPTZ | required |
| `sha256` | CHAR(64) | integrity hash |
| `status` | VARCHAR(24) | QUEUED, READY, FAILED, SUPERSEDED |
| `created_at` | TIMESTAMPTZ | default now |

### 3.15 `activity_logs` — Member 1

| Column | Type | Rules / notes |
|---|---|---|
| `id` | UUID | PK |
| `actor_user_id` | UUID | FK users.id, nullable for system events |
| `inspection_id` | UUID | FK inspections.id, nullable |
| `action` | VARCHAR(100) | stable action code |
| `entity_type` | VARCHAR(80) | required |
| `entity_id` | UUID | nullable |
| `request_id` | VARCHAR(100) | nullable |
| `ip_address` | INET | nullable; policy-controlled |
| `metadata_json` | JSONB | allowlisted, no secrets |
| `created_at` | TIMESTAMPTZ | default now |

Audit events should be append-only for application roles. Do not store passwords, bearer tokens, refresh tokens or unnecessary sensitive data in metadata.

## 4. Relationships and ownership

- One officer can create many inspections.
- An inspection has one primary product record in the initial version; multi-product inspections require a deliberate schema extension.
- An inspection can have multiple images and OCR result records.
- An inspection can have multiple compliance runs over time; each run retains its own ruleset snapshot.
- A compliance result has multiple findings.
- Findings may reference the exact rule version and evidence supporting the observation.
- Reports are versioned; regeneration creates a new report row rather than overwriting historical output.

## 5. Indexes and constraints

Implement at minimum:
- unique normalized `users.email`;
- unique `roles.name`;
- unique `inspections.inspection_number`;
- unique `legal_rules.rule_code`;
- unique (`rule_id`, `version_number`) on `rule_versions`;
- foreign-key indexes for all high-volume relationships;
- indexes on inspection status/date, creator/date, assignment/status;
- check constraints for positive file size, valid score range and valid confidence range;
- appropriate JSONB indexes only after query patterns are known.

Use PostgreSQL transactions for inspection creation, result persistence and state transitions. Avoid long-running OCR/AI work inside a database transaction.

## 6. Migration policy

- Every schema change must be an Alembic migration.
- Never edit an already-applied migration in a shared branch; create a new migration.
- Coordinate migrations that touch the same tables.
- Review generated SQL for destructive operations.
- Back up before production migrations and test upgrade/rollback in staging.
- Seed roles and legally reviewed reference data using repeatable scripts or controlled migrations.

## 7. Data lifecycle

Define organizational retention periods for accounts, inspections, images, OCR text, reports and logs. Implement archival and deletion workflows consistent with applicable law and organizational policy. Backups must have documented retention and restore testing. Avoid retaining raw images indefinitely without a defined purpose.
