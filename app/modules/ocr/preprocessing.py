import cv2


def preprocess_image(image_path: str):
    """
    Existing primary preprocessing:
    Grayscale + bilateral filtering + 2x resizing.
    """

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Unable to read image file")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    denoised = cv2.bilateralFilter(gray, 5, 50, 50)

    height, width = denoised.shape

    processed = cv2.resize(
        denoised,
        (width * 2, height * 2),
        interpolation=cv2.INTER_CUBIC
    )

    return processed


def preprocess_image_variants(image_path: str):
    """
    Generate multiple image versions for OCR comparison.
    The original image is never modified.
    """

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError("Unable to read image file")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # Method 1: Bilateral filtering + 2x resizing
    denoised = cv2.bilateralFilter(gray, 5, 50, 50)

    height, width = denoised.shape

    bilateral_2x = cv2.resize(
        denoised,
        (width * 2, height * 2),
        interpolation=cv2.INTER_CUBIC
    )

    # Method 2: CLAHE contrast enhancement
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    clahe_image = clahe.apply(gray)

    # Method 3: Grayscale + 2x resizing
    gray_2x = cv2.resize(
        gray,
        (width * 2, height * 2),
        interpolation=cv2.INTER_CUBIC
    )

    return {
        "bilateral_2x": bilateral_2x,
        "clahe": clahe_image,
        "gray_2x": gray_2x
    }
