# LegalMet AI — OCR Data Format

**Owner:** Member 2 (OCR)  
**Consumers:** Member 1 (inspection/product persistence), Member 3 (compliance engine), Member 4 (evidence/report)

## 1. Purpose

This document defines the canonical JSON exchanged by the OCR module. It separates raw machine output, parsed candidate values, confidence, provenance and human corrections. OCR extraction is not a legal validation. The compliance engine must not assume that an extracted value is correct merely because it is present.

## 2. Processing principles

- Preserve the original image and raw OCR text.
- Store the OCR engine name/version and language configuration.
- Preserve the exact source text for each extracted field.
- Represent uncertainty explicitly; do not invent missing values.
- Do not silently normalize ambiguous dates, amounts or quantities.
- Keep raw OCR candidates separate from officer-confirmed product data.
- Support multiple images per inspection and field evidence from a particular image.
- Confidence is a machine estimate, not a probability of legal correctness.
- Never use an LLM as the sole source of extracted facts without traceable source text and validation.

## 3. Canonical response schema

```json
{
  "schema_version": "1.0",
  "inspection_id": "UUID",
  "ocr_result_id": "UUID",
  "status": "COMPLETED",
  "engine": {
    "name": "TESSERACT",
    "version": "5.x",
    "languages": ["eng", "hin"]
  },
  "images": [
    {
      "image_id": "UUID",
      "image_role": "FRONT_LABEL",
      "processing_status": "COMPLETED",
      "raw_text": "Example extracted label text",
      "overall_confidence": 0.91,
      "fields": {}
    }
  ],
  "product": {
    "product_name": {
      "value": "Example Product",
      "raw_value": "EXAMPLE PRODUCT",
      "confidence": 0.96,
      "status": "EXTRACTED",
      "source": {
        "image_id": "UUID",
        "text_excerpt": "EXAMPLE PRODUCT",
        "page_or_region": null
      }
    },
    "brand_name": null,
    "manufacturer_name": null,
    "packer_name": null,
    "importer_name": null,
    "mrp": null,
    "net_quantity": null,
    "manufacture_date": null,
    "pack_date": null,
    "expiry_date": null,
    "best_before": null,
    "consumer_care": null,
    "unit_sale_price": null,
    "country_of_origin": null,
    "other_declarations": []
  },
  "warnings": [],
  "created_at": "2026-12-11T10:00:00Z"
}
```

The example is illustrative only. `null` means no reliable candidate was extracted. Do not substitute fabricated values.

## 4. Field object

Each extracted field uses this structure:

```json
{
  "value": "normalized candidate or original string",
  "raw_value": "exact OCR text",
  "confidence": 0.87,
  "status": "EXTRACTED",
  "source": {
    "image_id": "UUID",
    "text_excerpt": "printed text near the candidate",
    "bounding_box": {
      "x": 100,
      "y": 200,
      "width": 300,
      "height": 60
    }
  },
  "normalization": {
    "applied": false,
    "notes": null
  }
}
```

Allowed field statuses:
- `EXTRACTED`: candidate found and parsed;
- `LOW_CONFIDENCE`: candidate exists but needs review;
- `AMBIGUOUS`: multiple plausible candidates;
- `NOT_FOUND`: no candidate found;
- `UNREADABLE`: relevant region exists but cannot be read;
- `REVIEWED`: officer has confirmed/corrected the field (store reviewer metadata separately).

`confidence` is a number from `0.0` to `1.0`, or `null` if the OCR engine does not provide a meaningful score. Do not convert arbitrary engine scores to percentages without documenting the calibration.

## 5. Canonical product fields

| Field key | Type | Notes |
|---|---|---|
| `product_name` | Field object or null | Printed commodity/product description |
| `brand_name` | Field object or null | Brand/trade name if visible |
| `manufacturer_name` | Field object or null | Preserve complete declaration |
| `packer_name` | Field object or null | Separate from manufacturer |
| `importer_name` | Field object or null | Applicable imported goods |
| `mrp` | Field object or null | Preserve currency and inclusive-tax wording |
| `net_quantity` | Field object or null | Preserve number, unit and count where present |
| `manufacture_date` | Field object or null | Raw date string; normalized date only if unambiguous |
| `pack_date` | Field object or null | Keep separate from manufacture date |
| `expiry_date` | Field object or null | Preserve printed form |
| `best_before` | Field object or null | Preserve duration/wording |
| `consumer_care` | Field object or null | Address, phone, email and other printed details |
| `unit_sale_price` | Field object or null | Preserve unit basis and printed text |
| `country_of_origin` | Field object or null | Where present/applicable |
| `other_declarations` | array | Additional text blocks with source coordinates |

Do not assume all fields apply to every commodity or package. Applicability is determined by the compliance rules and legal context, not by OCR.

## 6. Quantity representation

Keep a parsed quantity structured without discarding the original text:

```json
{
  "raw_value": "Net Qty. 500 g",
  "value": {
    "amount": "500",
    "unit": "g",
    "count": null,
    "qualifier": null
  },
  "confidence": 0.94,
  "status": "EXTRACTED"
}
```

Use decimal strings for numeric values in interchange payloads where exact decimal representation matters. Do not convert mass, volume, length, area and count into one generic unit without a documented conversion.

## 7. MRP representation

```json
{
  "raw_value": "MRP ₹ 100.00 (incl. of all taxes)",
  "value": {
    "amount": "100.00",
    "currency": "INR",
    "tax_inclusive_text_found": true
  },
  "confidence": 0.92,
  "status": "EXTRACTED"
}
```

The OCR parser must not decide whether the printed MRP is legally correct. That is a separate rule check and may require context beyond the image.

## 8. Date representation

Preserve printed text first:

```json
{
  "raw_value": "Best Before 9 Months from Packaging",
  "value": {
    "kind": "DURATION",
    "text": "9 Months from Packaging",
    "date": null
  },
  "confidence": 0.89,
  "status": "EXTRACTED"
}
```

For an unambiguous explicit date, use `kind: "DATE"` and ISO date `YYYY-MM-DD`. Do not infer a calendar date from a duration unless the reference date and legal interpretation are explicit and separately recorded.

## 9. API response example

`GET /api/v1/inspections/{inspection_id}/ocr`

```json
{
  "success": true,
  "message": "OCR result fetched",
  "data": {
    "schema_version": "1.0",
    "inspection_id": "UUID",
    "ocr_result_id": "UUID",
    "status": "COMPLETED",
    "engine": {
      "name": "EASYOCR",
      "version": "1.x",
      "languages": ["en"]
    },
    "images": [],
    "product": {
      "product_name": null,
      "brand_name": null,
      "manufacturer_name": null,
      "packer_name": null,
      "importer_name": null,
      "mrp": null,
      "net_quantity": null,
      "manufacture_date": null,
      "pack_date": null,
      "expiry_date": null,
      "best_before": null,
      "consumer_care": null,
      "unit_sale_price": null,
      "country_of_origin": null,
      "other_declarations": []
    },
    "warnings": []
  },
  "error": null,
  "request_id": "req_..."
}
```

## 10. Human correction contract

Officer corrections must not overwrite the machine result. Persist:
- original OCR candidate;
- corrected value;
- field key;
- reviewer user ID;
- review timestamp;
- correction reason (required for material fields);
- linked inspection and OCR result ID.

The product record may hold the current officer-confirmed values while the OCR result remains immutable.

## 11. OCR quality and test requirements

Test:
- clear and blurred images;
- rotated, skewed and low-light images;
- multiple scripts and mixed-language labels;
- glare, folds and curved packaging;
- dense text and small fonts;
- duplicate images;
- invalid, oversized and malformed files;
- missing fields and multiple candidate matches.

Track field-level extraction precision/recall on a labelled test set. Report results by field and language. Do not claim production accuracy based only on a few manual examples.

## 12. Storage and privacy

Store raw OCR text and extracted fields only as long as needed under the approved retention policy. Restrict access by inspection scope. Do not expose raw image object keys or permanent public URLs to clients.
