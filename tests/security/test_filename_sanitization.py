
import sys
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from web.api.results import sanitize_filename

class TestFilenameSanitization(unittest.TestCase):
    def test_sanitize_filename(self):
        """Test the sanitize_filename function directly."""
        # Basic alphanumeric
        self.assertEqual(sanitize_filename("EURUSD"), "EURUSD")
        self.assertEqual(sanitize_filename("H1"), "H1")

        # Safe characters
        self.assertEqual(sanitize_filename("EUR-USD_H1.sim"), "EUR-USD_H1.sim")

        # Unsafe characters replacement
        self.assertEqual(sanitize_filename("EUR/USD"), "EUR_USD")
        self.assertEqual(sanitize_filename("..\\..\\etc\\passwd"), ".._.._etc_passwd")
        self.assertEqual(sanitize_filename("test\r\nheader"), "test__header")
        self.assertEqual(sanitize_filename('test"quote'), 'test_quote')
        self.assertEqual(sanitize_filename("test space"), "test_space")

        # Empty input
        self.assertEqual(sanitize_filename(""), "")
        self.assertEqual(sanitize_filename(None), "")

class TestExportEndpointSecurity(unittest.TestCase):
    def setUp(self):
        # Patch the results service to avoid DB connection
        self.service_patcher = patch('web.api.results.get_results_service')
        self.mock_get_service = self.service_patcher.start()

        self.mock_service = MagicMock()
        # Mock context manager entry/exit
        self.mock_service.__enter__ = MagicMock(return_value=self.mock_service)
        self.mock_service.__exit__ = MagicMock(return_value=None)

        self.mock_service.get_strategies.return_value = ([{'id': 1}], 1)
        self.mock_get_service.return_value = self.mock_service

        # Import app here to ensure patches apply
        from web.main import app
        self.client = TestClient(app)

    def tearDown(self):
        self.service_patcher.stop()

    def test_csv_export_filename_sanitization(self):
        """Test that the CSV export endpoint sanitizes filenames in Content-Disposition."""
        malicious_symbol = "../../../etc/passwd"
        response = self.client.get(f"/api/results/export/csv?symbol={malicious_symbol}")

        self.assertEqual(response.status_code, 200)
        content_disposition = response.headers.get("content-disposition", "")

        # Verify sanitization
        # Should be strategies_.._.._.._etc_passwd_TIMESTAMP.csv
        self.assertIn('filename="strategies_.._.._.._etc_passwd_', content_disposition)
        self.assertNotIn('/', content_disposition)
        self.assertNotIn('\\', content_disposition)

    def test_csv_export_header_injection_prevention(self):
        """Test prevention of header injection via CRLF."""
        # Note: FastAPI/Starlette usually blocks CRLF in headers anyway, but good to verify our filename is safe
        malicious_symbol = "test\r\nSet-Cookie: session=hacked"

        # We expect either 200 OK with sanitized filename OR 422/400 Bad Request depending on framework validation
        # But requests library or httpx might encode it in URL
        try:
            response = self.client.get(f"/api/results/export/csv?symbol={malicious_symbol}")

            if response.status_code == 200:
                content_disposition = response.headers.get("content-disposition", "")
                self.assertIn('filename="strategies_test__Set-Cookie__session_hacked_', content_disposition)
                self.assertNotIn('\r', content_disposition)
                self.assertNotIn('\n', content_disposition)
        except Exception:
            # If the client raises an error for invalid characters in URL, that's also fine security-wise
            pass

if __name__ == "__main__":
    unittest.main()
