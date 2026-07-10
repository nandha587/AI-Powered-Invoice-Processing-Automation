import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.database.connection import Base, get_db
from backend.api.auth import get_password_hash

# Create a test database engine
test_engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()

# Override dependency in app
app.dependency_overrides[get_db] = override_get_db

class TestAPIEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=test_engine)
        cls.client = TestClient(app)
        
    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(bind=test_engine)

    def test_read_root(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Running")

    def test_unauthorized_endpoints(self):
        # Accessing protected invoices endpoint without token should fail
        response = self.client.get("/api/invoices")
        self.assertEqual(response.status_code, 401)

    def test_login_auth_token(self):
        # Try bad credentials
        response = self.client.post(
            "/api/token",
            data={"username": "admin", "password": "wrongpassword"}
        )
        self.assertEqual(response.status_code, 401)
        
        # Try correct credentials
        response = self.client.post(
            "/api/token",
            data={"username": "admin", "password": "adminpassword"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("access_token", data)
        self.assertEqual(data["token_type"], "bearer")

    @patch("backend.api.endpoints.process_invoice_file")
    def test_invoice_upload_authorized(self, mock_process):
        # Mock the processor script output
        mock_process.return_value = {
            "status": "Success",
            "invoice_number": "INV-MOCK-777",
            "erp_transaction_id": "ERP-TXN-12345"
        }
        
        # Login to get token
        login_res = self.client.post(
            "/api/token",
            data={"username": "admin", "password": "adminpassword"}
        )
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Upload mock PDF file
        pdf_content = b"%PDF-1.4 mock pdf data"
        response = self.client.post(
            "/api/upload",
            files={"file": ("invoice_777.pdf", pdf_content, "application/pdf")},
            headers=headers
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Success")
        self.assertEqual(response.json()["invoice_number"], "INV-MOCK-777")

    def test_mock_erp_endpoint(self):
        payload = {
            "vendor_name": "Acme Corp",
            "invoice_number": "INV-101",
            "invoice_date": "2026-07-10",
            "amount": 250.0,
            "currency": "USD"
        }
        response = self.client.post("/api/mock-erp", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "Success")
        self.assertIn("transaction_id", response.json())

    def test_mock_erp_endpoint_error_vendor(self):
        payload = {
            "vendor_name": "ERR-VENDOR",  # Trigger error vendor rule
            "invoice_number": "INV-101",
            "invoice_date": "2026-07-10",
            "amount": 250.0,
            "currency": "USD"
        }
        response = self.client.post("/api/mock-erp", json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Transaction Rejected", response.json()["message"])

if __name__ == '__main__':
    unittest.main()
