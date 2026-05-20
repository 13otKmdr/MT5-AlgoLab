import pytest
import sys
import os
from fastapi.testclient import TestClient

# Add parent directory to sys.path to allow importing web
sys.path.append(os.getcwd())

from web.main import app

client = TestClient(app)

def test_discovery_launch_error_leakage(mocker):
    """
    Verify that an internal server error during discovery launch
    does not leak the actual exception trace to the client.
    """
    # Mock the get_discovery_runner to raise an exception
    mocker.patch("web.api.discovery.get_discovery_runner", side_effect=Exception("Secret Database Connection String Leaked!"))

    response = client.post(
        "/api/discovery/launch",
        json={"symbol": "EURUSD", "timeframe": "H1", "run_backtest": False}
    )

    assert response.status_code == 500
    assert "Secret Database Connection String Leaked!" not in response.text
    assert "An internal server error occurred while launching discovery." in response.text

if __name__ == "__main__":
    pytest.main(["-v", "tests/security/test_error_leakage.py"])
