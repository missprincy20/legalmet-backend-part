import shutil

import pytesseract
from pytesseract import Output

from app.core.config import settings


tesseract_cmd = settings.TESSERACT_CMD or shutil.which("tesseract")

if tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd


def extract_text(image, config="--psm 11"):
    """
    Extract text and calculate average word-level OCR confidence.
    Empty OCR results always receive 0.0 confidence.
    """

    try:
        extracted_text = pytesseract.image_to_string(
            image, lang="eng", config=config
        ).strip()

        data = pytesseract.image_to_data(
            image, lang="eng", config=config, output_type=Output.DICT
        )

        confidences = []

        for index, word in enumerate(data["text"]):
            if not word.strip():
                continue

            try:
                confidence = float(data["conf"][index])
            except (ValueError, TypeError):
                continue

            if 0 <= confidence <= 100:
                confidences.append(confidence)

        average_confidence = (
            sum(confidences) / len(confidences)
            if extracted_text and confidences
            else 0.0
        )

        return {
            "text": extracted_text,
            "confidence": round(average_confidence, 2)
        }

    except pytesseract.TesseractNotFoundError:
        raise RuntimeError(
            "Tesseract OCR is not installed or its path is incorrect."
        )
