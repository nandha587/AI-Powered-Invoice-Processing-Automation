import os
import shutil
import time
import httpx
from typing import Dict, Any, Tuple, Optional
from dotenv import load_dotenv
from PIL import ImageGrab
from backend.utils.logger import get_logger

load_dotenv()
logger = get_logger()

ERP_API_URL = os.getenv("ERP_API_URL", "http://localhost:8000/api/mock-erp")
EXCEPTIONS_DIR = os.getenv("EXCEPTIONS_DIR", "backend/exceptions")
os.makedirs(EXCEPTIONS_DIR, exist_ok=True)

def trigger_rpa_workflow(invoice_data: Dict[str, Any], file_path: str) -> Tuple[bool, str, Optional[str]]:
    """
    RPA Automation Orchestration (Module 7)
    Simulates entering invoice details into the ERP system.
    Returns: (success_bool, message, erp_transaction_id)
    """
    logger.info("RPA: Initializing RPA workflow connection...")
    
    # Simulate navigate and login delays
    time.sleep(0.5)
    logger.info("RPA: Logged into ERP successfully. Navigating to Invoice Entry...")
    time.sleep(0.5)
    
    # Prepare payload for ERP
    payload = {
        "vendor_name": invoice_data.get("vendor_name"),
        "invoice_number": invoice_data.get("invoice_number"),
        "invoice_date": invoice_data.get("invoice_date"),
        "amount": invoice_data.get("total_amount"),
        "currency": invoice_data.get("currency"),
        "po_number": invoice_data.get("po_number"),
    }
    
    try:
        logger.info(f"RPA: Typing invoice values for Invoice #{payload['invoice_number']}...")
        
        # Send data to ERP endpoint (mock API in our app or external system)
        # We run a client request. We will handle fallback if mock server is not running
        with httpx.Client(timeout=5.0) as client:
            response = client.post(ERP_API_URL, json=payload)
            
            if response.status_code == 200:
                resp_json = response.json()
                transaction_id = resp_json.get("transaction_id", f"TXN-ERP-{int(time.time())}")
                logger.info(f"RPA: Invoice saved successfully. ERP Transaction ID: {transaction_id}")
                return True, "RPA completed successfully.", transaction_id
            else:
                error_msg = f"ERP returned error code: {response.status_code} - {response.text}"
                raise RuntimeError(error_msg)
                
    except Exception as e:
        logger.error(f"RPA: Error occurred during invoice entry: {str(e)}")
        
        # Step 7 Error Action: Take screenshot
        screenshot_path = capture_rpa_screenshot(invoice_data.get("invoice_number", "unknown"))
        
        # Step 7 Error Action: Move PDF to Exception folder
        exception_pdf_path = move_pdf_to_exceptions(file_path)
        
        err_msg = (
            f"RPA entry failed: {str(e)}. "
            f"Screenshot saved to: {screenshot_path}. "
            f"Invoice moved to Exceptions: {exception_pdf_path}"
        )
        return False, err_msg, None

def capture_rpa_screenshot(invoice_number: str) -> str:
    """
    Captures desktop screenshot on RPA failure.
    Falls back to blank image file if GUI/ImageGrab is unavailable (headless).
    """
    screenshot_name = f"rpa_error_{invoice_number}_{int(time.time())}.png"
    screenshot_path = os.path.join(EXCEPTIONS_DIR, screenshot_name)
    
    try:
        logger.info("RPA Error: Capturing desktop screenshot...")
        # ImageGrab only works if display is available (Windows/macOS)
        screenshot = ImageGrab.grab()
        screenshot.save(screenshot_path)
        logger.info(f"RPA Error: Screenshot saved to {screenshot_path}")
    except Exception as ex:
        logger.warning(f"RPA Error: Could not capture screenshot via ImageGrab (headless env): {str(ex)}")
        # Save a dummy error image
        try:
            from PIL import Image, ImageDraw
            img = Image.new('RGB', (800, 600), color=(200, 50, 50))
            d = ImageDraw.Draw(img)
            d.text((50, 250), f"RPA Error Screen\nInvoice: {invoice_number}\nHeadless Fallback", fill=(255, 255, 255))
            img.save(screenshot_path)
            logger.info(f"RPA Error: Headless dummy screenshot saved to {screenshot_path}")
        except Exception as e2:
            logger.error(f"RPA Error: Could not write dummy screenshot: {str(e2)}")
            
    return screenshot_path

def move_pdf_to_exceptions(file_path: str) -> str:
    """
    Moves target PDF to exceptions folder.
    """
    if not os.path.exists(file_path):
        logger.warning(f"RPA Error: Source PDF file does not exist to move: {file_path}")
        return ""
        
    filename = os.path.basename(file_path)
    dest_path = os.path.join(EXCEPTIONS_DIR, filename)
    
    try:
        shutil.copy2(file_path, dest_path)
        logger.info(f"RPA Error: Copied file {filename} to Exceptions directory.")
        # Optional: remove original file
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"RPA Error: Removed source file {file_path}")
    except Exception as ex:
        logger.error(f"RPA Error: Failed to copy/move PDF to Exceptions: {str(ex)}")
        dest_path = file_path
        
    return dest_path
