from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

Base = declarative_base()

class Vendor(Base):
    """
    Vendor entity mapping the vendors table.
    Stores vendor details extracted from invoices.
    """
    __tablename__ = "vendors"

    vendor_id = Column(Integer, primary_key=True, autoincrement=True)
    vendor_name = Column(String(255), unique=True, nullable=False, index=True)
    gst = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)

    # Relationships
    invoices = relationship("Invoice", back_populates="vendor", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Vendor(id={self.vendor_id}, name='{self.vendor_name}')>"


class Invoice(Base):
    """
    Invoice entity mapping the invoices table.
    Stores metadata and financial information of processed invoices.
    """
    __tablename__ = "invoices"

    invoice_id = Column(Integer, primary_key=True, autoincrement=True)
    vendor_id = Column(Integer, ForeignKey("vendors.vendor_id"), nullable=False)
    invoice_number = Column(String(100), nullable=False, index=True)
    invoice_date = Column(Date, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    status = Column(String(50), default="Pending")  # Processed, Pending, Failed, Duplicate
    confidence = Column(Float, default=100.0)
    created_at = Column(DateTime, default=func.now())

    # Relationships
    vendor = relationship("Vendor", back_populates="invoices")

    def __repr__(self):
        return f"<Invoice(id={self.invoice_id}, number='{self.invoice_number}', amount={self.amount})>"


class ExceptionRecord(Base):
    """
    ExceptionRecord entity mapping the exceptions table.
    Tracks invoice processing failures, duplicate invoices, and errors.
    """
    __tablename__ = "exceptions"

    exception_id = Column(Integer, primary_key=True, autoincrement=True)
    invoice_number = Column(String(100), nullable=True)
    reason = Column(String(255), nullable=False)
    ocr_text = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<ExceptionRecord(id={self.exception_id}, reason='{self.reason}')>"


class ProcessingLog(Base):
    """
    ProcessingLog entity mapping the logs table.
    Keeps historical trace logs of the steps in the automation pipeline.
    """
    __tablename__ = "logs"

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    step = Column(String(100), nullable=False)  # OCR Started, OCR Completed, etc.
    status = Column(String(50), nullable=False)  # Success, Error, Info
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=func.now())

    def __repr__(self):
        return f"<ProcessingLog(id={self.log_id}, step='{self.step}', status='{self.status}')>"
