
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import importlib
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

import web.main

class TestCORSConfig(unittest.TestCase):

    def setUp(self):
        # Store original environment variable to restore later
        self.original_allowed_origins = os.environ.get("ALLOWED_ORIGINS")

    def tearDown(self):
        if self.original_allowed_origins:
            os.environ["ALLOWED_ORIGINS"] = self.original_allowed_origins
        else:
            if "ALLOWED_ORIGINS" in os.environ:
                del os.environ["ALLOWED_ORIGINS"]

        # Reset web.main to clean state (reload with original env if needed, or just let next test handle it)
        # We reload in each test anyway.

    def test_default_config_blocks_evil_origin(self):
        """Test that default configuration blocks unknown origins."""
        # Ensure ALLOWED_ORIGINS is not set for this test
        if "ALLOWED_ORIGINS" in os.environ:
            del os.environ["ALLOWED_ORIGINS"]

        importlib.reload(web.main)
        client = TestClient(web.main.app)

        response = client.options(
            "/",
            headers={
                "Origin": "http://evil.com",
                "Access-Control-Request-Method": "GET",
            }
        )
        # Should not contain ACAO header
        self.assertNotIn("access-control-allow-origin", response.headers)

    def test_default_config_allows_localhost(self):
        """Test that default configuration allows localhost:3000."""
        # Ensure ALLOWED_ORIGINS is not set for this test
        if "ALLOWED_ORIGINS" in os.environ:
            del os.environ["ALLOWED_ORIGINS"]

        importlib.reload(web.main)
        client = TestClient(web.main.app)

        origin = "http://localhost:3000"
        response = client.options(
            "/",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            }
        )
        self.assertEqual(response.headers.get("access-control-allow-origin"), origin)
        self.assertEqual(response.headers.get("access-control-allow-credentials"), "true")

    def test_custom_env_var_config(self):
        """Test that ALLOWED_ORIGINS env var is respected."""
        with patch.dict(os.environ, {"ALLOWED_ORIGINS": "https://myapp.com,https://api.myapp.com"}):
            importlib.reload(web.main)
            client = TestClient(web.main.app)

            # Test allowed origin
            allowed_origin = "https://myapp.com"
            response = client.options(
                "/",
                headers={
                    "Origin": allowed_origin,
                    "Access-Control-Request-Method": "GET",
                }
            )
            self.assertEqual(response.headers.get("access-control-allow-origin"), allowed_origin)

            # Test disallowed origin (localhost should now be blocked)
            disallowed_origin = "http://localhost:3000"
            response = client.options(
                "/",
                headers={
                    "Origin": disallowed_origin,
                    "Access-Control-Request-Method": "GET",
                }
            )
            self.assertNotIn("access-control-allow-origin", response.headers)

if __name__ == '__main__':
    unittest.main()
