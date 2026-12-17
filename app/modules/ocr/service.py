
import hashlib
import uuid

from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal

import cv2
import pytesseract

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.inspection_image import InspectionImage
from app.models.ocr_result import OCRResult
from app.models.product import Product
from app.models.user import User

from app.modules.inspections.service import get_inspection_by_id
from app.modules.activity_logs.service import create_activity_log
from app.modules.ocr.preprocessing import preprocess_image_variants
from app.modules.ocr.extractor import extract_text
from app.modules.ocr.field_parser import parse_product_fields


ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def detect_image_type(content: bytes):
    """Identify an image using its file signature."""

    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"

    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"

    if (
        len(content) >= 12
        and content[:4] == b"RIFF"
        and content[8:12] == b"WEBP"
    ):
        return "image/webp"

    return None


def process_product_image(image_path: str) -> dict:
    """
    Compare preprocessing variants and select the best OCR candidate.
    Also evaluate the original image sharpness.
    """

    blur_result = detect_blur(image_path)
    variants = preprocess_image_variants(image_path)

    best_candidate = None
    best_score = float("-inf")

    for method, processed_image in variants.items():
        ocr_result = extract_text(
            processed_image,
            config="--psm 11"
        )

        raw_text = ocr_result["text"]
        fields = parse_product_fields(raw_text)

        extracted_field_count = sum(
            value is not None and str(value).strip() != ""
            for value in fields.values()
        )

        confidence = ocr_result["confidence"]

        score = (extracted_field_count * 20) + confidence

        if score > best_score:
            best_score = score
            best_candidate = {
                "raw_text": raw_text,
                "confidence": confidence,
                "fields": fields,
                "processed_image": processed_image,
                "preprocessing_method": method
            }

    if best_candidate is None:
        raise RuntimeError("OCR could not produce a candidate.")

    best_candidate.update(blur_result)

    return best_candidate


def get_tesseract_version():
    """Return the installed Tesseract version safely."""

    try:
        return str(pytesseract.get_tesseract_version())
    except Exception:
        return None


def upload_inspection_images(
    db: Session,
    current_user: User,
    inspection_id: int,
    files: list[UploadFile],
    ip_address: str | None = None
):
    # 1. Verify inspection access.
    inspection = get_inspection_by_id(
        db,
        current_user,
        inspection_id
    )

    if not inspection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inspection not found"
        )

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload at least one image"
        )

    max_size = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024

    upload_dir = Path(settings.UPLOAD_DIR)
    processed_dir = upload_dir / "processed"

    upload_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    prepared_files = []

    # 2. Validate every image before saving.
    for file in files:

        original_filename = Path(
            file.filename or "image"
        ).name

        if len(original_filename) > 255:
            raise HTTPException(
                status_code=400,
                detail="Image filename is too long"
            )

        if file.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=415,
                detail=f"Unsupported image type: {original_filename}"
            )

        content = file.file.read(max_size + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail=f"Empty image file: {original_filename}"
            )

        if len(content) > max_size:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"Image exceeds {settings.MAX_IMAGE_SIZE_MB} MB: "
                    f"{original_filename}"
                )
            )

        detected_type = detect_image_type(content)

        if detected_type != file.content_type:
            raise HTTPException(
                status_code=415,
                detail=f"Invalid image content: {original_filename}"
            )

        prepared_files.append({
            "original_filename": original_filename,
            "mime_type": detected_type,
            "content": content,
            "extension": ALLOWED_IMAGE_TYPES[detected_type],
            "sha256": hashlib.sha256(content).hexdigest()
        })

    saved_paths = []
    uploaded_images = []

    try:

        # 3. Save original images and database records.
        for item in prepared_files:

            stored_filename = (
                f"{uuid.uuid4().hex}{item['extension']}"
            )

            file_path = upload_dir / stored_filename

            with file_path.open("wb") as output:
                output.write(item["content"])

            saved_paths.append(file_path)

            image = InspectionImage(
                inspection_id=inspection.id,
                uploaded_by=current_user.id,
                object_key=str(file_path.as_posix()),
                original_filename=item["original_filename"],
                mime_type=item["mime_type"],
                file_size_bytes=len(item["content"]),
                sha256=item["sha256"],
                upload_status="uploaded"
            )

            db.add(image)
            uploaded_images.append(image)

        db.flush()

        # 4. Process each uploaded image using OCR.
        successful_count = 0
        needs_review_count = 0
        failed_count = 0

        engine_version = get_tesseract_version()

        for image in uploaded_images:

            processed_path = None

            try:

                # Read original image dimensions.
                original = cv2.imread(image.object_key)

                if original is None:
                    raise ValueError("Unable to decode uploaded image")

                height, width = original.shape[:2]

                image.width_px = width
                image.height_px = height

                # Run preprocessing and OCR.
                result = process_product_image(image.object_key)

                raw_text = result["raw_text"]
                confidence = result["confidence"]
                blur_score = result["blur_score"]
                is_blurry = result["is_blurry"]
                fields = result["fields"]

                needs_review = (
                    is_blurry or confidence < 60
                )

                processing_status = (
                    "needs_review" if needs_review else "completed"
                )
                processed_image = result["processed_image"]

                # Save processed image separately.
                processed_filename = (
                    f"{image.id}_{uuid.uuid4().hex}.png"
                )

                processed_path = processed_dir / processed_filename

                if not cv2.imwrite(
                    str(processed_path),
                    processed_image
                ):
                    raise ValueError("Unable to save processed image")

                saved_paths.append(processed_path)

                image.processed_image_path = str(
                    processed_path.as_posix()
                )

                # Save OCR output, including empty OCR results.
                ocr_record = OCRResult(
                    inspection_id=inspection.id,
                    image_id=image.id,
                    engine_name="Tesseract",
                    engine_version=engine_version,
                    language_codes=["eng"],
                    raw_text=raw_text,
                    fields_json=fields,
                    overall_confidence=confidence,
                    processing_status=processing_status,
                    error_code=None,
                    processed_at=datetime.now(timezone.utc)
                )

                db.add(ocr_record)

                # Create a Product only when meaningful product information exists.
                product_fields = (
                    "product_name",
                    "manufacturer",
                    "net_quantity",
                    "mrp",
                    "manufacturing_date",
                    "expiry_date",
                    "unit_sale_price"
                )

                has_product_data = any(
                    fields.get(field) is not None
                    and fields.get(field) != ""
                    for field in product_fields
                )


                if has_product_data:

                    product = Product(
                        inspection_id=inspection.id,
                        product_name=fields.get("product_name"),
                        manufacturer=fields.get("manufacturer"),
                        net_quantity=fields.get("net_quantity"),
                        mrp=(
                            Decimal(str(fields["mrp"]))
                            if fields.get("mrp") is not None
                            else None
                        ),
                        manufacturing_date=fields.get(
                            "manufacturing_date"
                        ),
                        expiry_date=fields.get("expiry_date"),
                        consumer_care_details=fields.get(
                            "consumer_care_details"
                        ),
                        unit_sale_price=(
                            Decimal(str(fields["unit_sale_price"]))
                            if fields.get("unit_sale_price") is not None
                            else None
                        ),
                        original_image_path=image.object_key,
                        processed_image_path=str(
                            processed_path.as_posix()
                        ),
                        extracted_data=fields,
                        ocr_text=raw_text,
                        ocr_confidence=confidence
                    )

                    db.add(product)

                image.upload_status = "processed"
                successful_count += 1

            except Exception as exc:

                # Preserve the original image even if OCR fails.
                failed_count += 1
                image.upload_status = "failed"

                if processed_path and processed_path.exists():
                    processed_path.unlink()

                error_code = type(exc).__name__[:100]

                failed_result = OCRResult(
                    inspection_id=inspection.id,
                    image_id=image.id,
                    engine_name="Tesseract",
                    engine_version=engine_version,
                    language_codes=["eng"],
                    raw_text=None,
                    fields_json=None,
                    overall_confidence=None,
                    processing_status="failed",
                    error_code=error_code,
                    processed_at=datetime.now(timezone.utc)
                )

                db.add(failed_result)

        # 5. Record upload activity.
        create_activity_log(
            db=db,
            user_id=current_user.id,
            action="INSPECTION_IMAGES_UPLOADED",
            entity_type="inspection",
            entity_id=inspection.id,
            description="Inspection images uploaded and OCR processed",
            details={
                "image_count": len(uploaded_images),
                "successful_count": successful_count,
                "failed_count": failed_count,
                "image_ids": [
                    image.id for image in uploaded_images
                ]
            },
            ip_address=ip_address
        )

        # 6. Commit image, OCR and product records together.
        db.commit()

        for image in uploaded_images:
            db.refresh(image)

        return uploaded_images

    except Exception:
        db.rollback()

        # Remove saved files if the database transaction fails.
        for path in saved_paths:
            if path.exists():
                path.unlink()

        raise

def detect_blur(image_path: str) -> dict:
    """
    Estimate image sharpness using Laplacian variance.
    Higher variance generally indicates sharper image details.
    This is a heuristic, not a definitive blur measurement.
    """

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Unable to read image for blur detection")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    blur_score = cv2.Laplacian(
        gray,
        cv2.CV_64F
    ).var()

    return {
        "blur_score": round(float(blur_score), 2),
        "is_blurry": bool(blur_score < 100)
    }
