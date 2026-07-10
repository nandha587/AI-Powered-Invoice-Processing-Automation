import unittest
from unittest.mock import MagicMock
from backend.ai.validator import validate_invoice_data

class TestInvoiceValidation(unittest.TestCase):
    def setUp(self):
        # Create a mock database session
        self.db_session = MagicMock()
        
        # Happy path valid data
        self.valid_data = {
            "vendor_name": "Test Acme Corp",
            "invoice_number": "INV-10023",
            "invoice_date": "2026-07-10",
            "due_date": "2026-08-10",
            "po_number": "PO-99182",
            "gst_number": "27AAAAA1111A1Z1",
            "currency": "USD",
            "subtotal": 100.0,
            "tax": 10.0,
            "total_amount": 110.0,
            "payment_terms": "Net 30",
            "email": "info@acme.com",
            "phone": "+1-555-0199",
            "address": "123 Industrial Way, CA",
            "confidence": 98
        }

    def test_valid_invoice(self):
        # Mock repository check_duplicate to return None (no duplicate found)
        self.db_session.query().join().filter().filter().filter().filter().first.return_value = None
        
        result = validate_invoice_data(self.valid_data, self.db_session)
        self.assertEqual(result["status"], "Valid")
        self.assertEqual(result["reason"], "")

    def test_missing_invoice_number(self):
        data = self.valid_data.copy()
        data["invoice_number"] = ""
        result = validate_invoice_data(data, self.db_session)
        self.assertEqual(result["status"], "Invalid")
        self.assertIn("Invoice number missing", result["reason"])

    def test_missing_vendor_name(self):
        data = self.valid_data.copy()
        data["vendor_name"] = "Unknown Vendor"
        result = validate_invoice_data(data, self.db_session)
        self.assertEqual(result["status"], "Invalid")
        self.assertIn("Vendor name missing", result["reason"])

    def test_invalid_date_format(self):
        data = self.valid_data.copy()
        data["invoice_date"] = "10/07/2026"  # wrong format
        result = validate_invoice_data(data, self.db_session)
        self.assertEqual(result["status"], "Invalid")
        self.assertIn("Invalid date format", result["reason"])

    def test_non_positive_amount(self):
        data = self.valid_data.copy()
        data["total_amount"] = -10.0
        result = validate_invoice_data(data, self.db_session)
        self.assertEqual(result["status"], "Invalid")
        self.assertIn("total amount must be greater than zero", result["reason"])

    def test_mathematical_mismatch(self):
        data = self.valid_data.copy()
        data["subtotal"] = 100.0
        data["tax"] = 5.0
        data["total_amount"] = 110.0  # subtotal + tax = 105, but total = 110
        result = validate_invoice_data(data, self.db_session)
        self.assertEqual(result["status"], "Invalid")
        self.assertIn("Mathematical check mismatch", result["reason"])

    def test_duplicate_detection(self):
        # Mock repository to return an existing invoice (simulating duplicate found)
        mock_invoice = MagicMock()
        self.db_session.query().join().filter().filter().filter().filter().first.return_value = mock_invoice
        
        result = validate_invoice_data(self.valid_data, self.db_session)
        self.assertEqual(result["status"], "Invalid")
        self.assertIn("Duplicate invoice detected", result["reason"])

if __name__ == '__main__':
    unittest.main()
