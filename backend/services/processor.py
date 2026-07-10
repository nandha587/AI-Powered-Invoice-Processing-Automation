import os
from datetime import datetime
from sqlalchemy.orm import Session
from backend.database.repository import VendorRepository, InvoiceRepository, ExceptionRepository, LogRepository
from backend.ocr.engine import extract_text_from_images
from backend.utils.pdf_utils import is_searchable_pdf, extract_text_directly, convert_pdf_to_images
from backend.ai.extractor import extract_invoice_fields
from backend.ai.validator import validate_invoice_data
from backend.services.rpa_trigger import trigger_rpa_workflow
from backend.utils.logger import get_logger

logger = get_logger()

def process_invoice_file(file_path: str, db: Session) -> dict:
    """
    Main Invoice Processing Pipeline (Module 1 - 10 Orchestrator)
    Processes an invoice PDF: conversion -> OCR -> LLM extraction -> validation -> DB save -> RPA entry.
    """
    log_repo = LogRepository(db)
    exc_repo = ExceptionRepository(db)
    inv_repo = InvoiceRepository(db)
    vend_repo = VendorRepository(db)
    
    filename = os.path.basename(file_path)
    logger.info(f"Pipeline: Starting processing for invoice file: {filename}")
    log_repo.log("OCR Started", "Success", f"Processing initiated for file: {filename}")
    
    ocr_text = ""
    direct_extraction_successful = False
    
    try:
        # Step 1 & 2: Read PDF, convert, and run OCR (Module 1 & 2)
        # Resilient implementation: check if PDF contains digital text first
        if is_searchable_pdf(file_path):
            try:
                ocr_text = extract_text_directly(file_path)
                direct_extraction_successful = True
                logger.info("Pipeline: Text extracted directly from searchable PDF.")
                log_repo.log("OCR Completed", "Success", "Text extracted directly from searchable PDF.")
            except Exception as e:
                logger.warning(f"Pipeline: Direct text extraction failed, trying OCR: {str(e)}")
                
        if not direct_extraction_successful:
            # Fallback to PDF to Image conversion and OCR
            images = convert_pdf_to_images(file_path)
            if not images:
                raise RuntimeError("No pages could be extracted from PDF file.")
            
            ocr_text = extract_text_from_images(images)
            log_repo.log("OCR Completed", "Success", f"OCR text extraction completed. Length: {len(ocr_text)} chars")
            
        if not ocr_text.strip():
            raise ValueError("Extracted text is empty. PDF may be unreadable or blank.")
            
    except Exception as e:
        error_msg = f"Failed to extract text from PDF: {str(e)}"
        logger.error(f"Pipeline: {error_msg}")
        log_repo.log("OCR Completed", "Error", error_msg)
        exc_repo.create(reason="Unreadable PDF / OCR Failed", invoice_number=None, ocr_text=None)
        # Move file to exception folder
        shutil_move_fallback(file_path)
        return {"status": "Failed", "error": error_msg}

    # Step 3: AI Extraction (Module 3)
    logger.info("Pipeline: Invoking LLM / Heuristics Extraction module...")
    log_repo.log("AI Extraction", "Success", "Data extraction started.")
    try:
        extracted_data = extract_invoice_fields(ocr_text)
        logger.info(f"Pipeline: Extracted data fields: {extracted_data}")
    except Exception as e:
        error_msg = f"AI extraction failed: {str(e)}"
        logger.error(f"Pipeline: {error_msg}")
        log_repo.log("AI Extraction", "Error", error_msg)
        exc_repo.create(reason="Invalid OCR / Extraction failed", invoice_number=None, ocr_text=ocr_text)
        shutil_move_fallback(file_path)
        return {"status": "Failed", "error": error_msg}

    # Step 4 & 6: AI Validation and Duplicate check (Module 4 & 6)
    logger.info("Pipeline: Validating invoice structure and checking duplicates...")
    log_repo.log("Validation", "Success", "Validation started.")
    
    val_result = validate_invoice_data(extracted_data, db)
    
    if val_result["status"] == "Invalid":
        reason = val_result["reason"]
        logger.warning(f"Pipeline: Invoice validation failed. Reason: {reason}")
        log_repo.log("Validation", "Error", f"Validation failed: {reason}")
        
        # Save as exception
        exc_repo.create(
            reason=reason,
            invoice_number=extracted_data.get("invoice_number"),
            ocr_text=ocr_text
        )
        shutil_move_fallback(file_path)
        return {"status": "Invalid", "reason": reason, "extracted_data": extracted_data}
    
    # Step 5: Database Save (Module 5)
    logger.info("Pipeline: Validation passed. Persisting vendor and invoice to database...")
    log_repo.log("Database Save", "Success", "Saving invoice details to database...")
    
    try:
        # Resolve vendor
        vendor = vend_repo.get_or_create(
            name=extracted_data["vendor_name"],
            gst=extracted_data.get("gst_number"),
            email=extracted_data.get("email"),
            phone=extracted_data.get("phone")
        )
        
        # Create invoice record
        # Parse invoice_date string to python date object
        date_obj = datetime.strptime(extracted_data["invoice_date"], "%Y-%m-%d").date()
        invoice = inv_repo.create(
            vendor_id=vendor.vendor_id,
            invoice_number=extracted_data["invoice_number"],
            invoice_date=date_obj,
            amount=extracted_data["total_amount"],
            currency=extracted_data.get("currency", "USD"),
            status="Pending",
            confidence=extracted_data.get("confidence", 100.0)
        )
        logger.info(f"Pipeline: Saved invoice #{invoice.invoice_number} under Vendor '{vendor.vendor_name}'.")
    except Exception as e:
        error_msg = f"Database save failed: {str(e)}"
        logger.error(f"Pipeline: {error_msg}")
        log_repo.log("Database Save", "Error", error_msg)
        exc_repo.create(reason="Database error during save", invoice_number=extracted_data.get("invoice_number"), ocr_text=ocr_text)
        shutil_move_fallback(file_path)
        return {"status": "Failed", "error": error_msg}

    # Step 7: RPA Trigger (Module 7)
    logger.info(f"Pipeline: Triggering RPA workflow for Invoice #{invoice.invoice_number}...")
    log_repo.log("RPA Started", "Success", f"RPA workflow triggered for Invoice #{invoice.invoice_number}")
    
    rpa_success, rpa_msg, erp_txn_id = trigger_rpa_workflow(extracted_data, file_path)
    
    if rpa_success:
        # Update status to processed
        inv_repo.update_status(invoice.invoice_id, "Processed")
        log_repo.log("RPA Completed", "Success", f"RPA entry completed. ERP Txn ID: {erp_txn_id}")
        logger.info("Pipeline: Invoice fully processed and entered in ERP.")
        return {
            "status": "Success",
            "invoice_id": invoice.invoice_id,
            "invoice_number": invoice.invoice_number,
            "erp_transaction_id": erp_txn_id
        }
    else:
        # RPA entry failed
        inv_repo.update_status(invoice.invoice_id, "Failed")
        log_repo.log("RPA Completed", "Error", f"RPA entry failed: {rpa_msg}")
        
        exc_repo.create(
            reason=f"RPA/ERP Failure: {rpa_msg}",
            invoice_number=invoice.invoice_number,
            ocr_text=ocr_text
        )
        logger.warning(f"Pipeline: RPA processing failed: {rpa_msg}")
        return {
            "status": "Failed",
            "invoice_id": invoice.invoice_id,
            "error": rpa_msg
        }

def shutil_move_fallback(file_path: str):
    """
    Fallback utility to move invoice file to exceptions folder if it was not already moved by RPA.
    """
    try:
        exceptions_dir = os.getenv("EXCEPTIONS_DIR", "backend/exceptions")
        os.makedirs(exceptions_dir, exist_ok=True)
        if os.path.exists(file_path):
            filename = os.path.basename(file_path)
            dest = os.path.join(exceptions_dir, filename)
            import shutil
            shutil.copy2(file_path, dest)
            os.remove(file_path)
            logger.info(f"Pipeline Helper: Moved failed invoice to {dest}")
    except Exception as e:
        logger.error(f"Pipeline Helper: Could not move file to exception folder: {str(e)}")
