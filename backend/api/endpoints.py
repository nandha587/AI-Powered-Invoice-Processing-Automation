import os
import io
import time
import shutil
from datetime import datetime, date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.repository import InvoiceRepository, ExceptionRepository, VendorRepository, LogRepository
from backend.api.auth import (
    verify_password, get_password_hash, create_access_token, get_current_user,
    ADMIN_USERNAME, ADMIN_PASSWORD
)
from backend.api.schemas import (
    Token, InvoiceResponse, ExceptionResponse, LogResponse, DashboardStats, ERPInvoiceRequest
)
from backend.services.processor import process_invoice_file
from backend.reports.generator import generate_csv_report, generate_excel_report, generate_pdf_report
from backend.utils.logger import get_logger

logger = get_logger()
router = APIRouter()

MONITORED_DIR = os.getenv("MONITORED_DIR", "backend/uploads")
EXCEPTIONS_DIR = os.getenv("EXCEPTIONS_DIR", "backend/exceptions")

os.makedirs(MONITORED_DIR, exist_ok=True)
os.makedirs(EXCEPTIONS_DIR, exist_ok=True)

# ----------------- Authentication Endpoints -----------------

@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Standard OAuth2 password flow endpoint to retrieve JWT access tokens.
    """
    if form_data.username == ADMIN_USERNAME and form_data.password == ADMIN_PASSWORD:
        access_token = create_access_token(data={"sub": form_data.username})
        return {"access_token": access_token, "token_type": "bearer"}
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect username or password",
        headers={"WWW-Authenticate": "Bearer"},
    )

# ----------------- Invoice & Exception Processing -----------------

@router.post("/upload")
async def upload_invoice(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    POST /upload: Accept PDF uploads, save, and process immediately.
    """
    logger.info(f"API: Invoice upload request received for file: {file.filename}")
    
    # Input Validation: Allowed PDF only & File size validation
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF invoices are allowed."
        )
        
    # Read first chunk to validate size (max 15MB)
    max_size = 15 * 1024 * 1024
    file_bytes = await file.read()
    if len(file_bytes) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum limit of 15MB."
        )
        
    # Reset file pointer
    await file.seek(0)
    
    # Save the file to uploads monitored folder
    file_path = os.path.join(MONITORED_DIR, file.filename)
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"API: Failed to save file to {file_path}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not save uploaded file: {str(e)}"
        )
        
    # Trigger processing pipeline
    result = process_invoice_file(file_path, db)
    return result

@router.post("/process")
async def process_monitored_invoice(
    filename: str, 
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    POST /process: Process a specific invoice file already placed in the uploads directory.
    """
    file_path = os.path.join(MONITORED_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice file '{filename}' not found in uploads folder."
        )
    result = process_invoice_file(file_path, db)
    return result

@router.post("/reprocess")
async def reprocess_failed_invoice(
    filename: str, 
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    POST /reprocess: Move a file back from Exceptions directory and retry pipeline.
    """
    exception_path = os.path.join(EXCEPTIONS_DIR, filename)
    target_path = os.path.join(MONITORED_DIR, filename)
    
    if not os.path.exists(exception_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice '{filename}' not found in Exceptions directory."
        )
        
    try:
        # Move back to uploads directory
        shutil.copy2(exception_path, target_path)
        os.remove(exception_path)
        logger.info(f"API: Moved '{filename}' back to uploads directory for reprocessing.")
    except Exception as e:
        logger.error(f"API: Reprocess move failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to move file back: {str(e)}"
        )
        
    result = process_invoice_file(target_path, db)
    return result

# ----------------- Query & Listing Endpoints -----------------

@router.get("/invoices", response_model=List[InvoiceResponse])
def get_invoices(
    vendor: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    GET /invoices: List processed invoices with filters (vendor name, date range, status).
    """
    inv_repo = InvoiceRepository(db)
    return inv_repo.list_invoices(
        vendor_name=vendor,
        start_date=start_date,
        end_date=end_date,
        status=status
    )

@router.get("/invoice/{id}", response_model=InvoiceResponse)
def get_invoice_by_id(
    id: int, 
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    GET /invoice/{id}: Retrieve detailed information on a single invoice record.
    """
    inv_repo = InvoiceRepository(db)
    invoice = inv_repo.get_by_id(id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice record with ID {id} not found."
        )
    return invoice

@router.get("/exceptions", response_model=List[ExceptionResponse])
def get_exceptions(
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    GET /exceptions: List all processing failures and invalid invoice logs.
    """
    exc_repo = ExceptionRepository(db)
    return exc_repo.list_all()

@router.get("/logs", response_model=List[LogResponse])
def get_processing_logs(
    limit: int = 100, 
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    GET /logs: Retrieve recent system execution logs.
    """
    log_repo = LogRepository(db)
    return log_repo.get_recent_logs(limit=limit)

# ----------------- Dashboard Statistics -----------------

@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_statistics(
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    GET /dashboard/stats: Collect metrics on total counts, statuses, average confidence, etc.
    """
    inv_repo = InvoiceRepository(db)
    exc_repo = ExceptionRepository(db)
    
    invoices = inv_repo.list_invoices()
    exceptions = exc_repo.list_all()
    
    total_invoices = len(invoices) + len(exceptions)
    processed = sum(1 for i in invoices if i.status == "Processed")
    pending = sum(1 for i in invoices if i.status == "Pending")
    failed = sum(1 for i in invoices if i.status == "Failed")
    
    # Calculate duplicates
    duplicates = sum(1 for e in exceptions if "duplicate" in e.reason.lower())
    
    # Calculate average confidence
    avg_conf = 0.0
    if invoices:
        avg_conf = sum(i.confidence for i in invoices) / len(invoices)
        
    return {
        "total_invoices": total_invoices,
        "processed": processed,
        "pending": pending,
        "failed": failed,
        "duplicates": duplicates,
        "average_confidence": round(avg_conf, 2),
        "processing_time_sec": 4.8  # Simulated average processing speed in seconds
    }

# ----------------- Report Downloads -----------------

@router.get("/reports/download")
def download_exception_reports(
    format: str = "csv", 
    db: Session = Depends(get_db),
    username: str = Depends(get_current_user)
):
    """
    GET /reports/download: Download processing failure logs in CSV, Excel, or PDF.
    """
    exc_repo = ExceptionRepository(db)
    exceptions = exc_repo.list_all()
    
    fmt = format.lower()
    if fmt == "csv":
        content = generate_csv_report(exceptions)
        media = "text/csv"
        filename = f"exception_report_{int(time.time())}.csv"
    elif fmt == "excel":
        content = generate_excel_report(exceptions)
        media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        filename = f"exception_report_{int(time.time())}.xlsx"
    elif fmt == "pdf":
        content = generate_pdf_report(exceptions)
        media = "application/pdf"
        filename = f"exception_report_{int(time.time())}.pdf"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported report format. Must be csv, excel, or pdf."
        )
        
    return StreamingResponse(
        io.BytesIO(content),
        media_type=media,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

# ----------------- Mock ERP API Endpoint -----------------

@router.post("/mock-erp")
async def mock_erp_invoice_entry(payload: ERPInvoiceRequest):
    """
    POST /mock-erp: Simulates the target ERP Invoice Entry form API.
    Used by the RPA workflow to enter invoice records.
    Returns success or validation codes based on vendor name.
    """
    logger.info(f"ERP: Received invoice entry request from RPA: {payload}")
    
    # Simulate business rule: fail if Vendor Name is "ERR-VENDOR" for testing exceptions
    if payload.vendor_name.upper() == "ERR-VENDOR":
        return JSONResponse(
            status_code=400,
            content={"message": "ERP Transaction Rejected: Vendor blacklisted or invalid vendor code."}
        )
        
    # Return simulated confirmation number
    txn_id = f"ERP-TXN-{int(time.time())}-{payload.invoice_number}"
    return {
        "status": "Success",
        "message": "Invoice saved in ERP ledger.",
        "transaction_id": txn_id
    }
