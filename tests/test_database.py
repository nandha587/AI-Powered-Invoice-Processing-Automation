import unittest
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.models.entities import Base
from backend.database.repository import VendorRepository, InvoiceRepository, ExceptionRepository, LogRepository

class TestDatabaseRepositories(unittest.TestCase):
    def setUp(self):
        # Create in-memory SQLite database for fast unit testing
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()
        
        self.vendor_repo = VendorRepository(self.db)
        self.invoice_repo = InvoiceRepository(self.db)
        self.exception_repo = ExceptionRepository(self.db)
        self.log_repo = LogRepository(self.db)

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)

    def test_vendor_creation_and_retrieval(self):
        # Test creation
        vendor = self.vendor_repo.create("Test Corp", "GSTIN-1234", "test@corp.com", "+1-123")
        self.assertIsNotNone(vendor.vendor_id)
        self.assertEqual(vendor.vendor_name, "Test Corp")
        
        # Test retrieval
        retrieved = self.vendor_repo.get_by_name("Test Corp")
        self.assertEqual(retrieved.vendor_id, vendor.vendor_id)

    def test_vendor_get_or_create(self):
        v1 = self.vendor_repo.get_or_create("Acme Corp", email="acme@corp.com")
        v2 = self.vendor_repo.get_or_create("Acme Corp", gst="VAT-1122")
        
        # Should return same vendor object
        self.assertEqual(v1.vendor_id, v2.vendor_id)
        self.assertEqual(v1.email, "acme@corp.com")
        self.assertEqual(v2.gst, "VAT-1122")

    def test_invoice_creation_and_filters(self):
        vendor = self.vendor_repo.create("Invoice Issuer Inc")
        
        # Create invoice
        inv = self.invoice_repo.create(
            vendor_id=vendor.vendor_id,
            invoice_number="INV-2026-001",
            invoice_date=date(2026, 7, 10),
            amount=450.0,
            currency="EUR",
            status="Processed",
            confidence=95.0
        )
        self.assertIsNotNone(inv.invoice_id)
        
        # Test filters
        invoices = self.invoice_repo.list_invoices(vendor_name="Issuer")
        self.assertEqual(len(invoices), 1)
        self.assertEqual(invoices[0].invoice_number, "INV-2026-001")
        
        # Check duplicate
        dup = self.invoice_repo.check_duplicate("Invoice Issuer Inc", "INV-2026-001", 450.0, date(2026, 7, 10))
        self.assertIsNotNone(dup)
        
        # Try checking different amount -> not a duplicate
        no_dup = self.invoice_repo.check_duplicate("Invoice Issuer Inc", "INV-2026-001", 500.0, date(2026, 7, 10))
        self.assertIsNone(no_dup)

    def test_exception_logging(self):
        exc = self.exception_repo.create("File Format Invalid", "INV-99", "Raw text data")
        self.assertIsNotNone(exc.exception_id)
        
        all_exceptions = self.exception_repo.list_all()
        self.assertEqual(len(all_exceptions), 1)
        self.assertEqual(all_exceptions[0].reason, "File Format Invalid")

    def test_processing_logs(self):
        log = self.log_repo.log("OCR Started", "Success", "Beginning text extraction")
        self.assertIsNotNone(log.log_id)
        
        recent = self.log_repo.get_recent_logs(5)
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0].step, "OCR Started")

if __name__ == '__main__':
    unittest.main()
