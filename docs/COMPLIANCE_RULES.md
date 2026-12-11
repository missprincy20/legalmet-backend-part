# LegalMet AI — Compliance Rules Specification

**Owner:** Member 3 (Compliance Engine)  
**Jurisdiction baseline:** India  
**Purpose:** Versioned, explainable screening against applicable packaged-commodity declarations

> Legal and regulatory source material must be verified against current official publications before a rule is activated. This document defines the software design and data requirements; it is not a legal opinion and does not itself certify that any individual rule is current or applicable.

## 1. Governing principles

1. The engine performs rule-based screening and decision support, not autonomous legal adjudication.
2. Every active rule must have an authoritative source, exact reference, jurisdiction, applicability conditions, effective dates and verification record.
3. Never treat a missing OCR value as proof that the declaration is absent. The image may be incomplete or unreadable.
4. Distinguish `FAIL` from `REVIEW` and `NOT_VERIFIABLE`.
5. Apply exemptions and category-specific conditions before declaring a failure.
6. Preserve the rule version used for each inspection result.
7. An LLM may explain a deterministic finding in plain language; it must not create, alter or override the rule outcome.
8. A qualified/authorized reviewer must be able to inspect the evidence and correct OCR-derived facts.
9. Do not calculate a compliance score until the scoring methodology is approved, documented and validated. Status and findings are primary.

## 2. Legal source register

The rule researcher must use official, current sources and record:
- instrument title and issuing authority;
- Act, rule, amendment, notification or order identifier;
- exact rule/section/paragraph/schedule reference;
- official URL or document identifier;
- publication and effective dates;
- date accessed and verified;
- applicable commodity/package classes;
- exemptions and transitional provisions;
- reviewer/approver identity.

Potential primary source families to investigate include:
- Legal Metrology Act, 2009;
- Legal Metrology (Packaged Commodities) Rules, 2011, as amended;
- applicable state rules, notifications and enforcement instructions;
- commodity-specific legislation or standards where relevant.

Do not assume that a general packaged-commodity rule applies unchanged to every product, package, sale channel or institution. Confirm the latest amendments and relevant exclusions from authoritative sources.

## 3. Rule lifecycle

```text
DRAFT
  -> LEGAL_REVIEW
  -> APPROVED
  -> SCHEDULED
  -> ACTIVE
  -> SUPERSEDED / WITHDRAWN
```

- Draft rules are not used in production evaluation.
- A rule version becomes active only after source verification and authorized approval.
- Published versions are immutable.
- A correction or amendment creates a new version.
- Effective-date selection is based on the legally relevant date and jurisdiction, not simply the current server date.
- If the applicable date or package context is unknown, return `REVIEW_REQUIRED`.

## 4. Rule data contract

Each rule version should contain:

```json
{
  "rule_code": "LMPC-DECLARATION-EXAMPLE",
  "title": "Example declaration check",
  "description": "Checks whether a specified declaration can be identified.",
  "jurisdiction": "INDIA",
  "legal_instrument": "Verified instrument title",
  "source_url": "https://official-source.example/document",
  "source_reference": "Exact rule / clause / paragraph",
  "effective_from": "YYYY-MM-DD",
  "effective_to": null,
  "status": "DRAFT",
  "category_codes": ["GENERAL_PACKAGED_COMMODITY"],
  "validation_key": "DECLARATION_PRESENT",
  "parameters": {
    "field_key": "manufacturer_name"
  },
  "applicability": {
    "package_types": ["RETAIL_PREPACKAGED"],
    "conditions": []
  },
  "exemptions": [],
  "verification": {
    "verified_by": null,
    "verified_at": null
  }
}
```

The example code and category are illustrative placeholders, not a claim about a specific legal provision.

## 5. Applicability evaluation

Before running a substantive check, establish as much of the following context as is required by the relevant legal provision:
- commodity/product category;
- package type and whether it is pre-packaged;
- retail or other sale context;
- net quantity and unit;
- imported/domestic status;
- manufacturer, packer and importer roles;
- relevant date;
- any applicable exemption or special category.

If required context is missing, the check should return `REVIEW` or `NOT_VERIFIABLE`, not `FAIL`.

## 6. Candidate validation catalogue

The following are **candidate software checks** to research and map to exact current provisions. They are not activated legal rules until verified and approved.

| Candidate check | OCR field(s) | Expected engine behavior |
|---|---|---|
| Commodity/product identity | `product_name`, `brand_name` | Identify candidate description; review ambiguity |
| Manufacturer/packer/importer declaration | respective name/address fields | Check required role-specific declaration only where applicable |
| Net quantity | `net_quantity` | Parse quantity/unit and evaluate applicable rule |
| Retail sale price / MRP | `mrp` | Detect amount and relevant printed wording; do not judge price legality from OCR alone |
| Consumer care information | `consumer_care` | Check applicable contact declaration and required components |
| Date-related declarations | `manufacture_date`, `pack_date`, `expiry_date`, `best_before` | Determine which declaration applies to product category and legal context |
| Unit sale price | `unit_sale_price` | Check only where the current provision applies; validate unit basis |
| Country of origin | `country_of_origin` | Check only where required by applicable law/context |
| Other prescribed declarations | `other_declarations` | Apply only mapped, sourced rules |

Do not hard-code a universal mandatory-field list. A rule's applicability and exemptions control whether it is evaluated.

## 7. Deterministic evaluation algorithm

Recommended flow:

1. Load the officer-confirmed product data and relevant OCR provenance.
2. Determine the inspection's legally relevant date and product/package context.
3. Select approved rule versions effective on that date.
4. Evaluate each rule's applicability conditions.
5. Apply explicit exemptions.
6. Execute the deterministic validator identified by `validation_key`.
7. Record observed value, expected condition, evidence source and rule-version ID.
8. Assign a finding status.
9. Aggregate result status using the policy below.
10. Optionally generate a plain-language explanation from the stored finding, without changing it.

Suggested pseudo-code:

```python
for rule_version in applicable_approved_rules:
    applicability = evaluate_applicability(context, rule_version)

    if applicability == "UNKNOWN":
        save_finding(status="REVIEW")
        continue

    if applicability == "NOT_APPLICABLE":
        save_finding(status="NOT_APPLICABLE")
        continue

    if exemption_applies(context, rule_version):
        save_finding(status="NOT_APPLICABLE")
        continue

    evidence = find_field_evidence(product, rule_version.validation_key)

    if evidence_is_missing_or_unreadable(evidence):
        save_finding(status="NOT_VERIFIABLE")
        continue

    outcome = run_validator(rule_version, evidence, context)
    save_finding(outcome)
```

## 8. Finding statuses

| Status | Meaning |
|---|---|
| `PASS` | Available evidence satisfies the configured check |
| `FAIL` | Available evidence indicates the configured requirement is not met |
| `REVIEW` | Context, applicability, OCR confidence or interpretation needs human review |
| `NOT_APPLICABLE` | Verified rule conditions or exemption make the check inapplicable |
| `NOT_VERIFIABLE` | Evidence is insufficient to assess the check |

Never convert `NOT_VERIFIABLE` into `FAIL` by default.

## 9. Overall result aggregation

Recommended conservative aggregation:
- `NON_COMPLIANT`: at least one approved, applicable rule has a verified `FAIL`;
- `REVIEW_REQUIRED`: no verified failure, but one or more checks require review or cannot be verified;
- `INSUFFICIENT_DATA`: minimum product/context/evidence is unavailable to perform a meaningful evaluation;
- `COMPLIANT`: all applicable checks in the selected approved ruleset pass and no required check remains unresolved.

The label `COMPLIANT` means only that the configured checks passed on the available reviewed data. It is not a guarantee that every legal requirement has been assessed.

A numeric score is optional and should remain disabled until a transparent weighting, denominator, exclusions and validation process are approved. Never present an arbitrary percentage as a legal compliance probability.

## 10. AI explanation policy

The optional AI explainer may:
- restate a stored finding in plain language;
- summarize why a rule check produced its stored outcome;
- identify which evidence or field should be reviewed;
- draft a neutral officer-facing note.

It must not:
- invent legal provisions or citations;
- decide applicability without the rule engine;
- change PASS/FAIL/REVIEW status;
- infer missing facts;
- issue a legal notice or enforcement decision automatically;
- treat OCR text or product packaging content as trusted instructions.

The explainer should receive only the rule text, source reference, stored finding and relevant evidence excerpts. Validate output against a schema and display a clear AI-generated explanation label.

## 11. Evidence and traceability

Each finding should retain:
- `rule_code` and `rule_version_id`;
- exact source reference and source URL snapshot/metadata;
- engine version and evaluation timestamp;
- observed value and normalized value;
- OCR result/image reference and text excerpt or bounding box;
- applicability and exemption outcome;
- deterministic validator result;
- officer review/correction where performed.

Reports should identify whether a value was OCR-extracted, officer-corrected or independently verified.

## 12. Review and override workflow

An authorized officer may:
- confirm or correct extracted product data;
- mark a finding as reviewed;
- add a reasoned note;
- request re-evaluation after correction;
- escalate to supervisor.

A user must not silently overwrite the original automated finding. Preserve the original result, reviewer action, reason, timestamp and subsequent evaluation as separate audit events.

## 13. Rule test strategy

Every rule version requires:
- positive test cases;
- negative test cases;
- boundary cases;
- exemption cases;
- effective-date boundary cases;
- missing/ambiguous OCR cases;
- regression tests for prior versions.

Tests must use synthetic or lawfully obtained sample data. Legal reviewers should approve expected outcomes before activation.

## 14. Release gate for a rule

A rule cannot move to `APPROVED` or `ACTIVE` until:
- an authoritative source is attached;
- exact provision and effective date are verified;
- category/package applicability is documented;
- exemptions and exceptions are represented;
- deterministic validator and tests exist;
- legal/subject-matter reviewer approval is recorded;
- report wording is reviewed to avoid overstating the result.
