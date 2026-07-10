import re
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database.repository import InvoiceRepository
from backend.utils.logger import get_logger

logger = get_logger()

def validate_invoice_data(data: Dict[str, Any], db: Session) -> Dict[str, Any]:
    """
    Validation Engine (Module 4 & 6)
    Validates the structure, math correctness, format, and duplication status of extracted invoice data.
    """
    logger.info("AI Validator: Starting validation rules execution...")
    
    # 1. Invoice Number exists
    inv_num = data.get("invoice_number", "").strip()
    if not inv_num or inv_num == "INV-MOCK-999" or inv_num == "":
        logger.warning("AI Validator: Validation failed - invoice number missing.")
        return {"status": "Invalid", "reason": "Invoice number missing", "confidence": data.get("confidence", 0)}

    # 2. Vendor name exists
    vendor_name = data.get("vendor_name", "").strip()
    if not vendor_name or vendor_name == "Unknown Vendor" or vendor_name == "":
        logger.warning("AI Validator: Validation failed - vendor name missing.")
        return {"status": "Invalid", "reason": "Vendor name missing", "confidence": data.get("confidence", 0)}

    # 3. Date format valid (YYYY-MM-DD)
    date_str = data.get("invoice_date", "").strip()
    try:
        invoice_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        logger.warning(f"AI Validator: Validation failed - invalid date format '{date_str}'.")
        return {"status": "Invalid", "reason": f"Invalid date format '{date_str}'. Expected YYYY-MM-DD", "confidence": data.get("confidence", 0)}

    # 4. Amount > 0
    total_amount = float(data.get("total_amount", 0.0))
    if total_amount <= 0:
        logger.warning(f"AI Validator: Validation failed - total amount ({total_amount}) is non-positive.")
        return {"status": "Invalid", "reason": "Invoice total amount must be greater than zero", "confidence": data.get("confidence", 0)}

    # 5. Currency format
    currency = data.get("currency", "").strip().upper()
    # Simple ISO currency code check (3 letters)
    if not re.match(r"^[A-Z]{3}$", currency):
        # Clean currency if it's symbol (e.g. $ -> USD)
        if currency == "$" or currency == "US$":
            currency = "USD"
        elif currency == "€":
            currency = "EUR"
        elif currency == "£":
            currency = "GBP"
        elif currency == "₹":
            currency = "INR"
        else:
            logger.warning(f"AI Validator: Validation failed - invalid currency format '{currency}'.")
            return {"status": "Invalid", "reason": f"Invalid currency code format '{currency}'. Expected standard 3-letter code", "confidence": data.get("confidence", 0)}
    data["currency"] = currency

    # 6. GST format (simple check for alphanumeric if provided)
    gst = data.get("gst_number", "").strip()
    if gst:
        # Standard GSTIN (India) is 15 characters, but VAT can be different lengths.
        # Let's perform a generic alphanumeric-with-hyphens syntax check.
        if not re.match(r"^[A-Z0-9-]{5,20}$", gst, re.IGNORECASE):
            logger.warning(f"AI Validator: Validation failed - invalid GST/VAT format '{gst}'.")
            return {"status": "Invalid", "reason": f"Invalid GST/VAT number format '{gst}'", "confidence": data.get("confidence", 0)}

    # 7. Tax calculation & Total validation (Total = Subtotal + Tax)
    subtotal = float(data.get("subtotal", 0.0))
    tax = float(data.get("tax", 0.0))
    
    # Allow 0.05 rounding tolerance
    if abs((subtotal + tax) - total_amount) > 0.05:
        logger.warning(f"AI Validator: Validation failed - mathematical mismatch: Subtotal ({subtotal}) + Tax ({tax}) != Total ({total_amount}).")
        return {
            "status": "Invalid",
            "reason": f"Mathematical check mismatch: subtotal ({subtotal}) + tax ({tax}) != total ({total_amount})",
            "confidence": data.get("confidence", 0)
        }

    # 8. Duplicate invoice detection
    invoice_repo = InvoiceRepository(db)
    duplicate_inv = invoice_repo.check_duplicate(
        vendor_name=vendor_name,
        invoice_number=inv_num,
        amount=total_amount,
        invoice_date=invoice_date
    )
    if duplicate_inv:
        logger.warning(f"AI Validator: Validation failed - Duplicate invoice detected: Vendor '{vendor_name}', No '{inv_num}'.")
        return {"status": "Invalid", "reason": "Duplicate invoice detected in records", "confidence": data.get("confidence", 0)}

    logger.info("AI Validator: All validation checks passed successfully.")
    return {
        "status": "Valid",
        "reason": "",
        "confidence": data.get("confidence", 100)
    }
