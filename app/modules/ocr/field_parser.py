
import re


def parse_product_fields(ocr_text: str) -> dict:
    text = ocr_text or ""

    def find_first(patterns):
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    # Product name: first prefer an explicitly labelled product name.
    product_name = find_first([
        r"\b(?:Product\s*Name|Name\s*of\s*Product)\s*[:.-]\s*([^\n]+)"
    ])

    # Handle a product name split across lines by OCR.
    # Example: Chicken | / - / Masala -> Chicken Masala
    if not product_name:
        split_name = re.search(
            r"(?m)^\s*([A-Za-z][A-Za-z ]{1,25})\s*\|?\s*\n"
            r"\s*[-??|]+\s*\n"
            r"\s*([A-Za-z][A-Za-z ]{1,25})\s*$",
            text
        )

        if split_name:
            product_name = (
                split_name.group(1).strip()
                + " "
                + split_name.group(2).strip()
            )

    # MRP: extract only a numeric amount associated with MRP.
    mrp_text = find_first([
        r"\bM\.?\s*R\.?\s*P\.?\s*(?:Rs\.?)?\s*[:.]?\s*(?:Rs\.?)?\s*(\d{1,6}(?:\.\d{1,2})?)"
    ])

    try:
        mrp = float(mrp_text) if mrp_text else None
    except ValueError:
        mrp = None

    # Net quantity: normal labels and OCR-split labels.
    net_quantity = find_first([
        r"\bNet\s*(?:Wt\.?|Weight|Qty\.?|Quantity)\s*[:.]?\s*(\d+(?:\.\d+)?\s*(?:kg|g|gm|mg|ml|l|litre|liter))\b",
        r"\bNet\s*Wi[\s\S]{0,150}?eight\s*:\s*(\d+(?:\.\d+)?\s*(?:kg|g|gm|mg|ml|l))\b"
    ])

    # Manufacturing / packed date.
    manufacturing_date = find_first([
        r"\b(?:Mfg\s*Date|Mfg\.?|MFD|Manufacturing\s*Date|Manufactured\s*Date|Pkd\.?\s*Date|Packed\s*Date)\s*[:.]?\s*([0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{2,4})",
        r"\b(?:Mfg\s*Date|Mfg\.?|MFD|Manufacturing\s*Date|Manufactured\s*Date|Pkd\.?\s*Date|Packed\s*Date)\s*[:.]?\s*([A-Za-z]{3,9}\s+\d{4})"
    ])

    # Calendar expiry dates only; duration is not a calendar date.
    expiry_date = find_first([
        r"\b(?:Expiry\s*Date|Exp\.?\s*Date|Use\s*By\s*Date|Use\s*Before)\s*[:.]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        r"\b(?:Expiry\s*Date|Exp\.?\s*Date|Use\s*By\s*Date|Use\s*Before)\s*[:.]?\s*([A-Za-z]{3,9}\s+\d{4})"
    ])

    manufacturer = find_first([
        r"\b(?:Manufactured\s*by|Mfd\.?\s*by|Processed\s*and\s*packed\s*by|Comr?ise\s*and\s*packed\s*by)\s*[:.]?\s*([^\n]+)"
    ])

    # Extract a phone number close to the consumer-care label.
    consumer_care = None

    care_match = re.search(
        r"(?:Consumer\s*Care|Customer\s*Care)[^\n]*(?:\n[^\n]*){0,5}",
        text,
        re.IGNORECASE
    )

    if care_match:
        nearby_lines = care_match.group(0).splitlines()

        for line in nearby_lines:
            candidates = re.findall(
                r"(?<!\d)(?:\+?\d[\d -]{6,16}\d)(?!\d)",
                line
            )

            for candidate in candidates:
                digits = re.sub(r"\D", "", candidate)

                if 10 <= len(digits) <= 13:
                    consumer_care = candidate.strip()
                    break

            if consumer_care:
                break

    # Fallback: accept an explicitly labelled Tel/Phone number
    # only when a consumer-care section is present.
    if not consumer_care and re.search(
        r"(?:Consumer\s*Care|Customer\s*Care)",
        text,
        re.IGNORECASE
    ):
        phone_match = re.search(
            r"\b(?:Tel|Phone|Contact)\s*[:.]?\s*(\+?\d[\d -]{6,16}\d)",
            text,
            re.IGNORECASE
        )

        if phone_match:
            digits = re.sub(r"\D", "", phone_match.group(1))
            if 10 <= len(digits) <= 13:
                consumer_care = phone_match.group(1).strip()

    unit_sale_price_text = find_first([
        r"\bUnit\s*Sale\s*Price\s*[:.]?\s*(?:Rs\.?)?\s*(\d+(?:\.\d{1,2})?)"
    ])

    try:
        unit_sale_price = (
            float(unit_sale_price_text)
            if unit_sale_price_text else None
        )
    except ValueError:
        unit_sale_price = None

    return {
        "product_name": product_name,
        "manufacturer": manufacturer,
        "net_quantity": net_quantity,
        "mrp": mrp,
        "manufacturing_date": manufacturing_date,
        "expiry_date": expiry_date,
        "consumer_care_details": consumer_care,
        "unit_sale_price": unit_sale_price
    }
