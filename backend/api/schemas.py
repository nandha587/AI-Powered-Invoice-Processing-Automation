from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class VendorBase(BaseModel):
    vendor_name: str
    gst: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

class VendorResponse(VendorBase):
    vendor_id: int

    class Config:
        from_attributes = True

class InvoiceBase(BaseModel):
    invoice_number: str
    invoice_date: date
    amount: float
    currency: str
    status: str
    confidence: float

class InvoiceResponse(InvoiceBase):
    invoice_id: int
    vendor_id: int
    created_at: datetime
    vendor: VendorResponse

    class Config:
        from_attributes = True

class ExceptionResponse(BaseModel):
    exception_id: int
    invoice_number: Optional[str] = None
    reason: str
    ocr_text: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class LogResponse(BaseModel):
    log_id: int
    step: str
    status: str
    message: str
    timestamp: datetime

    class Config:
        from_attributes = True

class DashboardStats(BaseModel):
    total_invoices: int
    processed: int
    pending: int
    failed: int
    duplicates: int
    average_confidence: float
    processing_time_sec: float

class ERPInvoiceRequest(BaseModel):
    vendor_name: str
    invoice_number: str
    invoice_date: str
    amount: float
    currency: str = "USD"
    po_number: Optional[str] = None
