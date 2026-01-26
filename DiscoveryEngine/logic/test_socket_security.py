
import pytest
import unittest
from DiscoveryEngine.bridge.socket_client import SocketClient

class TestSocketSecurity(unittest.TestCase):
    def test_comma_rejection_in_validate_input(self):
        client = SocketClient()
        # Test that comma is rejected
        with self.assertRaises(ValueError) as cm:
            client._validate_input("val,ue", "test_field")
        self.assertIn("Invalid characters", str(cm.exception))

    def test_comma_rejection_in_params(self):
        client = SocketClient()
        # Test that params containing commas are rejected
        params = ["param1", "param2,withcomma"]

        # We expect validation to fail during get_custom_buffer
        # Since we can't easily mock the socket connection logic without more setup,
        # we rely on the input validation happening BEFORE connection.

        with self.assertRaises(ValueError) as cm:
            client.get_custom_buffer(
                symbol="EURUSD",
                timeframe_minutes=60,
                indicator_name="TestInd",
                buffer_index=0,
                count=100,
                params=params
            )
        self.assertIn("Invalid characters", str(cm.exception))

    def test_valid_inputs(self):
        client = SocketClient()
        # Should not raise exception
        try:
            client._validate_input("valid_value", "test_field")
            client._validate_input("123.45", "number_string")
        except ValueError:
            self.fail("_validate_input raised ValueError unexpectedly!")

if __name__ == '__main__':
    unittest.main()
