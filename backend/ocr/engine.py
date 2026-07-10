import os
import pytesseract
import numpy as np
from PIL import Image
from dotenv import load_dotenv
from backend.ocr.preprocessor import preprocess_for_ocr, load_cv_image
from backend.utils.logger import get_logger

# Load environment variables
load_dotenv()

logger = get_logger()

# Configure pytesseract path
TESSERACT_CMD = os.getenv("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    logger.info(f"Tesseract path configured to: {TESSERACT_CMD}")
else:
    logger.warning(
        f"Tesseract path '{TESSERACT_CMD}' does not exist. "
        "If Tesseract is in system PATH, pytesseract will use default. Otherwise, OCR will fail."
    )

def extract_text_from_image(image_input) -> str:
    """
    Load image, preprocess it, and extract text using pytesseract OCR.
    Handles fallbacks gracefully.
    """
    try:
        # Step 1: Preprocess image
        logger.info("OCR: Starting image preprocessing...")
        processed_img = preprocess_for_ocr(image_input)
        
        # Step 2: Convert cv2 image back to PIL for pytesseract if needed
        # pytesseract can read numpy arrays directly, but PIL is safer
        pil_img = Image.fromarray(processed_img)
        
        # Step 3: Run OCR
        logger.info("OCR: Running Tesseract OCR engine...")
        raw_text = pytesseract.image_to_string(pil_img)
        logger.info(f"OCR: Successfully extracted {len(raw_text)} characters.")
        return raw_text.strip()
        
    except Exception as e:
        logger.error(f"OCR: Error during extraction: {str(e)}")
        # Provide a fallback status or raise
        raise RuntimeError(f"OCR execution failed: {str(e)}")

def extract_text_from_images(images: list) -> str:
    """
    Extract and concatenate text from multiple page images.
    """
    full_text = []
    for idx, img in enumerate(images):
        logger.info(f"OCR: Processing page {idx + 1}/{len(images)}...")
        page_text = extract_text_from_image(img)
        full_text.append(f"--- PAGE {idx + 1} ---\n{page_text}")
    return "\n\n".join(full_text)
