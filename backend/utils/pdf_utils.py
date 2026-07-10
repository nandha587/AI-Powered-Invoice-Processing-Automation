import os
from typing import List, Tuple
from PIL import Image
from pypdf import PdfReader
from pdf2image import convert_from_path
from backend.utils.logger import get_logger

logger = get_logger()

def is_searchable_pdf(pdf_path: str) -> bool:
    """
    Check if the PDF file has extractable text on any page.
    """
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            text = page.extract_text()
            if text and len(text.strip()) > 20:  # Threshold of characters to consider it searchable
                return True
    except Exception as e:
        logger.error(f"Error checking searchable status of PDF: {str(e)}")
    return False

def extract_text_directly(pdf_path: str) -> str:
    """
    Extract text directly from searchable PDF file using pypdf.
    """
    try:
        logger.info(f"Direct Extraction: Extracting text from searchable PDF '{os.path.basename(pdf_path)}'...")
        reader = PdfReader(pdf_path)
        full_text = []
        for idx, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            full_text.append(f"--- PAGE {idx + 1} ---\n{text}")
        return "\n\n".join(full_text).strip()
    except Exception as e:
        logger.error(f"Direct Extraction failed: {str(e)}")
        raise

def convert_pdf_to_images(pdf_path: str) -> List[Image.Image]:
    """
    Convert all pages of a PDF file to PIL Images using pdf2image.
    Requires Poppler to be installed on system.
    """
    try:
        logger.info(f"PDF Convert: Converting '{os.path.basename(pdf_path)}' pages to images...")
        # Resolve path
        abs_path = os.path.abspath(pdf_path)
        images = convert_from_path(abs_path)
        logger.info(f"PDF Convert: Converted {len(images)} pages successfully.")
        return images
    except Exception as e:
        logger.warning(
            f"PDF Convert: Could not convert PDF to images using pdf2image: {str(e)}. "
            "Please ensure Poppler is installed and added to system path."
        )
        raise RuntimeError(
            "Poppler dependency missing or error occurred during PDF-to-image conversion. "
            f"Details: {str(e)}"
        )
