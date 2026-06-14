from unittest.mock import patch
from fastapi.responses import HTMLResponse

import unittest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import sys
import os

# Mock dependencies before importing app
sys.modules['web.services.progress_monitor'] = MagicMock()
sys.modules['web.services.discovery_runner'] = MagicMock()
sys.modules['web.services.results_service'] = MagicMock()

# Import app
from web.main import app

class TestSecurityHeaders(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("web.main.templates.TemplateResponse", return_value=HTMLResponse("Mock"))
    def test_security_headers_present(self, mock_template):
        """Test that security headers are present in responses."""
        response = self.client.get("/")

        # Check standard security headers
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(response.headers.get("X-XSS-Protection"), "1; mode=block")
        self.assertEqual(response.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")

        # Check Content-Security-Policy
        csp = response.headers.get("Content-Security-Policy")
        self.assertIsNotNone(csp)
        self.assertIn("default-src 'self'", csp)
        self.assertIn("script-src 'self'", csp)
        # We know we need unsafe-inline for styles based on analysis
        self.assertIn("style-src 'self' 'unsafe-inline'", csp)

if __name__ == "__main__":
    unittest.main()
