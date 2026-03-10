import unittest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import sys
import os

sys.path.append(os.getcwd())

# Mock dependencies
sys.modules['web.services.progress_monitor'] = MagicMock()
sys.modules['web.services.discovery_runner'] = MagicMock()
sys.modules['web.services.results_service'] = MagicMock()

from web.main import app
import time

class TestRateLimit(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_rate_limit_enforced(self):
        """Test that rate limits are enforced after 10 requests"""
        # We need to mock the time to prevent real delays
        # but for this test, just hitting it 11 times in a loop should be fast enough
        # Actually, let's just make 11 requests
        # But discovery/launch requires valid body
        # Let's mock the endpoint or just hit it with invalid data
        # Since rate limiter runs before validation in FastAPI? No, middleware runs before routing.
        # Wait, if middleware runs before routing, it should return 429 even for 404 or 422 if path matches.

        for i in range(10):
            response = self.client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1"}, headers={"X-Forwarded-For": "1.2.3.4"})
            # Even if it returns 500 or 422, it's counted
            self.assertNotEqual(response.status_code, 429)

        # 11th request should be rate limited
        response = self.client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1"}, headers={"X-Forwarded-For": "1.2.3.4"})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()["detail"], "Too Many Requests")

        # But another IP should be fine
        response = self.client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1"}, headers={"X-Forwarded-For": "5.6.7.8"})
        self.assertNotEqual(response.status_code, 429)

if __name__ == "__main__":
    unittest.main()
