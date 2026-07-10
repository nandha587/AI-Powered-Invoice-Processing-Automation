from datetime import date, datetime
from typing import List, Optional, Tuple
from sqlalchemy import desc
from sqlalchemy.orm import Session
from backend.models.entities import Vendor, Invoice, ExceptionRecord, ProcessingLog

class VendorRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, vendor_id: int) -> Optional[Vendor]:
        return self.db.query(Vendor).filter(Vendor.vendor_id == vendor_id).first()

    def get_by_name(self, name: str) -> Optional[Vendor]:
        return self.db.query(Vendor).filter(Vendor.vendor_name == name).first()

    def create(self, name: str, gst: Optional[str] = None, email: Optional[str] = None, phone: Optional[str] = None) -> Vendor:
        vendor = Vendor(vendor_name=name, gst=gst, email=email, phone=phone)
        self.db.add(vendor)
        self.db.commit()
        self.db.refresh(vendor)
        return vendor

    def get_or_create(self, name: str, gst: Optional[str] = None, email: Optional[str] = None, phone: Optional[str] = None) -> Vendor:
        vendor = self.get_by_name(name)
        if not vendor:
            vendor = self.create(name, gst, email, phone)
        else:
            # Optionally update fields if they were empty
            updated = False
            if gst and not vendor.gst:
                vendor.gst = gst
                updated = True
            if email and not vendor.email:
                vendor.email = email
                updated = True
            if phone and not vendor.phone:
                vendor.phone = phone
                updated = True
            if updated:
                self.db.commit()
                self.db.refresh(vendor)
        return vendor

    def list_all(self) -> List[Vendor]:
        return self.db.query(Vendor).all()


class InvoiceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, invoice_id: int) -> Optional[Invoice]:
        return self.db.query(Invoice).filter(Invoice.invoice_id == invoice_id).first()

    def list_invoices(self, vendor_name: Optional[str] = None, 
                      start_date: Optional[date] = None, 
                      end_date: Optional[date] = None, 
                      status: Optional[str] = None) -> List[Invoice]:
        query = self.db.query(Invoice).join(Vendor)
        
        if vendor_name:
            query = query.filter(Vendor.vendor_name.contains(vendor_name))
        if start_date:
            query = query.filter(Invoice.invoice_date >= start_date)
        if end_date:
            query = query.filter(Invoice.invoice_date <= end_date)
        if status:
            query = query.filter(Invoice.status == status)
            
        return query.order_by(desc(Invoice.created_at)).all()

    def create(self, vendor_id: int, invoice_number: str, invoice_date: date, 
               amount: float, currency: str, status: str = "Pending", 
               confidence: float = 100.0) -> Invoice:
        invoice = Invoice(
            vendor_id=vendor_id,
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            amount=amount,
            currency=currency,
            status=status,
            confidence=confidence
        )
        self.db.add(invoice)
        self.db.commit()
        self.db.refresh(invoice)
        return invoice

    def update_status(self, invoice_id: int, status: str) -> Optional[Invoice]:
        invoice = self.get_by_id(invoice_id)
        if invoice:
            invoice.status = status
            self.db.commit()
            self.db.refresh(invoice)
        return invoice

    def check_duplicate(self, vendor_name: str, invoice_number: str, 
                        amount: float, invoice_date: date) -> Optional[Invoice]:
        """
        Duplicate Detection (Module 6)
        Checks if an invoice already exists with the same Vendor Name, Invoice Number, Amount, and Date.
        """
        return self.db.query(Invoice)\
            .join(Vendor)\
            .filter(Vendor.vendor_name == vendor_name)\
            .filter(Invoice.invoice_number == invoice_number)\
            .filter(Invoice.amount == amount)\
            .filter(Invoice.invoice_date == invoice_date)\
            .first()


class ExceptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, reason: str, invoice_number: Optional[str] = None, ocr_text: Optional[str] = None) -> ExceptionRecord:
        record = ExceptionRecord(
            invoice_number=invoice_number,
            reason=reason,
            ocr_text=ocr_text
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_all(self) -> List[ExceptionRecord]:
        return self.db.query(ExceptionRecord).order_by(desc(ExceptionRecord.created_at)).all()


class LogRepository:
    def __init__(self, db: Session):
        self.db = db

    def log(self, step: str, status: str, message: str) -> ProcessingLog:
        log_entry = ProcessingLog(
            step=step,
            status=status,
            message=message
        )
        self.db.add(log_entry)
        self.db.commit()
        self.db.refresh(log_entry)
        return log_entry

    def get_recent_logs(self, limit: int = 100) -> List[ProcessingLog]:
        return self.db.query(ProcessingLog).order_by(desc(ProcessingLog.timestamp)).limit(limit).all()
