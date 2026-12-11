# LegalMet AI — API Contract

**Base URL (local):** `http://localhost:8000/api/v1`  
**Production:** HTTPS only  
**Format:** JSON unless an endpoint explicitly uses `multipart/form-data` or binary output  
**IDs:** UUID strings  
**Timestamps:** ISO 8601 UTC

This document is the shared interface contract for all four developers. Implement the documented paths and payloads consistently. If a contract must change, update this document and notify all module owners before merging.

## 1. Conventions

### 1.1 Authentication

Protected endpoints use:

```http
Authorization: Bearer <access_token>
```

Access tokens are short-lived. Refresh tokens are rotated and revoked server-side. Do not put access tokens in URLs or logs. Prefer secure HttpOnly cookies for browser refresh-token storage, with CSRF protection where applicable. The exact browser token transport must be agreed before frontend implementation.

### 1.2 Success envelope

```json
{
  "success": true,
  "message": "Request completed",
  "data": {},
  "error": null,
  "request_id": "req_01H..."
}
```

### 1.3 Error envelope

```json
{
  "success": false,
  "message": "The request could not be completed",
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "details": [
      {
        "field": "email",
        "message": "Enter a valid email address"
      }
    ]
  },
  "request_id": "req_01H..."
}
```

`error.details` may be an object or array according to the error type, but its shape must remain documented and stable. Never return stack traces, SQL errors, secrets or internal paths to clients.

### 1.4 Pagination

List endpoints use:

```text
?page=1&page_size=20
```

Maximum page size: 100. Response:

```json
{
  "success": true,
  "message": "Records fetched",
  "data": {
    "items": [],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total_items": 0,
      "total_pages": 0
    }
  },
  "error": null,
  "request_id": "req_01H..."
}
```

### 1.5 Standard status codes

- `200` successful read/update;
- `201` resource created;
- `202` background job accepted;
- `204` successful deletion/revocation with no response body, only where used;
- `400` invalid state or malformed request;
- `401` missing/invalid authentication;
- `403` authenticated but not authorized;
- `404` resource not found or not visible to caller;
- `409` duplicate/conflicting state;
- `413` upload too large;
- `415` unsupported media type;
- `422` schema/field validation failure;
- `429` rate limit exceeded;
- `500` unexpected server error;
- `503` dependency unavailable.

## 2. Authentication APIs — Member 1

### `POST /auth/login`

Request:

```json
{
  "email": "officer@example.gov.in",
  "password": "user-supplied-password"
}
```

Response `200` (token fields depend on agreed cookie/header strategy):

```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "<opaque-or-jwt-access-token>",
    "token_type": "bearer",
    "expires_in": 900,
    "user": {
      "id": "UUID",
      "full_name": "Officer Name",
      "email": "officer@example.gov.in",
      "roles": ["OFFICER"]
    }
  },
  "error": null,
  "request_id": "req_..."
}
```

Do not reveal whether an email exists in failed-login messages.

### `POST /auth/refresh`

Uses the refresh-token transport agreed for the client. Rotates refresh token and returns a new access token. Reuse of a revoked token family should revoke the family and require re-authentication.

### `POST /auth/logout`

Revokes the current refresh-token session. Return `200` or `204` according to implementation and document the chosen behavior.

### `POST /auth/register`

Production registration should normally be invitation/admin-controlled. If enabled, require an invitation or authorized admin role. Do not expose unrestricted officer registration by default.

### `GET /auth/me`

Returns the authenticated user profile and roles.

## 3. User and profile APIs — Member 1

### `GET /users/me`

Returns current officer profile.

### `PATCH /users/me`

Request (partial update):

```json
{
  "full_name": "Officer Name",
  "phone": "+91XXXXXXXXXX",
  "department": "Legal Metrology"
}
```

Only allowlisted profile fields may be changed by the user. Role, active status and employee verification must be admin-controlled.

## 4. Dashboard APIs — Member 1

### `GET /dashboard/stats`

Optional filters: `from_date`, `to_date`, `assigned_to` (authorized roles only).

Response data:

```json
{
  "total_inspections": 120,
  "pending_inspections": 14,
  "completed_inspections": 96,
  "review_required": 7,
  "failed_processing": 3,
  "compliance_breakdown": {
    "compliant": 55,
    "non_compliant": 31,
    "review_required": 10
  }
}
```

Values are examples only. Counts must be calculated from persisted records and scoped to the caller's permitted department/records.

## 5. Inspection APIs — Member 1

### `POST /inspections`

Creates a draft inspection.

Request:

```json
{
  "location_name": "Inspection location",
  "location_address": "Optional address",
  "inspection_date": "2026-12-11T10:30:00Z",
  "assigned_to": null
}
```

Response `201`:

```json
{
  "success": true,
  "message": "Inspection created",
  "data": {
    "id": "UUID",
    "inspection_number": "LM-2026-000001",
    "status": "DRAFT",
    "ocr_status": "NOT_STARTED",
    "compliance_status": "NOT_STARTED",
    "created_at": "2026-12-11T10:30:00Z"
  },
  "error": null,
  "request_id": "req_..."
}
```

### `GET /inspections`

Filters: `page`, `page_size`, `status`, `ocr_status`, `compliance_status`, `from_date`, `to_date`, `search`.

### `GET /inspections/{inspection_id}`

Returns inspection, product summary, processing statuses and latest result summaries, subject to access scope.

### `PATCH /inspections/{inspection_id}`

Updates permitted draft fields. Submitted/completed inspections require a controlled workflow, not unrestricted edits.

### `POST /inspections/{inspection_id}/submit`

Submits the inspection and freezes fields that should not be edited without a reopen/revision action.

### `GET /inspections/{inspection_id}/activity`

Returns paginated audit/activity events visible to the caller.

## 6. Image upload and OCR APIs — Member 2

### `POST /inspections/{inspection_id}/images`

Content type: `multipart/form-data`.

Fields:
- `files`: one or more image files;
- `image_role`: optional role for all files or per-file metadata in a future contract.

Allowed formats: JPEG, PNG, WEBP, subject to actual file-signature validation and configured limits. The backend must enforce count, file-size, image-dimension and decompression limits.

Response `201`:

```json
{
  "success": true,
  "message": "Images uploaded",
  "data": {
    "images": [
      {
        "id": "UUID",
        "image_role": "FRONT_LABEL",
        "mime_type": "image/jpeg",
        "file_size_bytes": 245123,
        "upload_status": "UPLOADED"
      }
    ]
  },
  "error": null,
  "request_id": "req_..."
}
```

### `POST /inspections/{inspection_id}/ocr`

Enqueues OCR for uploaded images. Return `202 Accepted`:

```json
{
  "success": true,
  "message": "OCR processing queued",
  "data": {
    "inspection_id": "UUID",
    "job_id": "UUID",
    "ocr_status": "QUEUED",
    "status_url": "/api/v1/inspections/UUID/processing-status"
  },
  "error": null,
  "request_id": "req_..."
}
```

### `GET /inspections/{inspection_id}/ocr`

Returns OCR results in the schema specified in `OCR_FORMAT.md`.

### `PATCH /inspections/{inspection_id}/product`

Allows an authorized officer to correct extracted product fields. Preserve original OCR output and record who changed a value, when and why.

## 7. Compliance APIs — Member 3

### `POST /inspections/{inspection_id}/compliance`

Enqueues compliance evaluation after OCR data is available or manually reviewed. Return `202 Accepted` with job and status.

### `GET /inspections/{inspection_id}/compliance`

Returns the latest compliance run and findings:

```json
{
  "success": true,
  "message": "Compliance result fetched",
  "data": {
    "result_id": "UUID",
    "status": "REVIEW_REQUIRED",
    "score": null,
    "engine_version": "1.0.0",
    "evaluated_at": "2026-12-11T11:00:00Z",
    "findings": [
      {
        "id": "UUID",
        "field_key": "mrp",
        "status": "PASS",
        "observed_value": "₹100",
        "rule_code": "RULE-CODE",
        "rule_version_id": "UUID",
        "explanation": "Declaration detected; officer verification may still be required."
      }
    ],
    "disclaimer": "Automated screening support; not a final legal determination."
  },
  "error": null,
  "request_id": "req_..."
}
```

Allowed finding states: `PASS`, `FAIL`, `REVIEW`, `NOT_APPLICABLE`, `NOT_VERIFIABLE`.

Allowed result states: `COMPLIANT`, `NON_COMPLIANT`, `REVIEW_REQUIRED`, `INSUFFICIENT_DATA`.

### `GET /rules`

Filters: `category`, `active_on`, `page`, `page_size`. Return source reference, version and effective dates. Do not expose unpublished draft rules to ordinary officers.

## 8. Evidence APIs — Member 4

### `POST /inspections/{inspection_id}/evidence`

Creates evidence metadata linked to an inspection, image, finding or officer note. Binary uploads use the approved private-storage upload flow.

### `GET /inspections/{inspection_id}/evidence`

Returns authorized evidence metadata and short-lived access URLs where appropriate. Never return permanent public object URLs for private evidence.

## 9. Report APIs — Member 4

### `POST /inspections/{inspection_id}/reports`

Enqueues PDF generation. Return `202 Accepted` with report ID and status.

### `GET /inspections/{inspection_id}/reports`

Lists report versions and statuses.

### `GET /reports/{report_id}/download`

After authorization, stream the PDF or issue a short-lived signed URL. Do not expose the underlying storage bucket.

## 10. Processing status

### `GET /inspections/{inspection_id}/processing-status`

Response:

```json
{
  "success": true,
  "message": "Processing status fetched",
  "data": {
    "inspection_status": "SUBMITTED",
    "ocr_status": "COMPLETED",
    "compliance_status": "PROCESSING",
    "report_status": "NOT_REQUESTED",
    "updated_at": "2026-12-11T11:00:00Z"
  },
  "error": null,
  "request_id": "req_..."
}
```

## 11. Health endpoints

- `GET /health/live`: process is alive; no dependency checks.
- `GET /health/ready`: checks required dependencies such as database and queue availability.

Do not expose sensitive infrastructure details in public health responses.

## 12. API ownership and registration

| API group | Module owner |
|---|---|
| `/auth/*`, `/users/*` | Member 1 |
| `/dashboard/*` | Member 1 |
| `/inspections/*` core lifecycle | Member 1 |
| `/inspections/*/images`, `/ocr` | Member 2 |
| `/inspections/*/compliance`, `/rules` | Member 3 |
| `/inspections/*/evidence`, `/reports/*` | Member 4 |

Each module exports its own router. Central registration is maintained in `app/api/router.py`.

## 13. Contract change policy

1. Propose changes in a pull request that updates this file.
2. Notify affected module owners.
3. Update Pydantic schemas, frontend service types and tests together.
4. Avoid breaking changes within `/api/v1`; introduce a new version or a backward-compatible field where needed.
5. Keep OpenAPI output aligned with this document.
