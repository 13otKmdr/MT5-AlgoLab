
import pytest
from pydantic import ValidationError
import sys
import os

# Add parent directory to sys.path to allow importing web
sys.path.append(os.getcwd())

from web.api.discovery import LaunchDiscoveryRequest

def test_launch_discovery_request_validation():
    # Valid request
    req = LaunchDiscoveryRequest(
        symbol="EURUSD",
        timeframe="H1"
    )
    assert req.symbol == "EURUSD"

    # Invalid symbol with path traversal
    with pytest.raises(ValidationError):
        LaunchDiscoveryRequest(
            symbol="../../etc/passwd",
            timeframe="H1"
        )

    # Invalid symbol with special characters
    with pytest.raises(ValidationError):
        LaunchDiscoveryRequest(
            symbol="EUR/USD",
            timeframe="H1"
        )

    # Valid category
    req = LaunchDiscoveryRequest(
        category="crypto",
        timeframe="H1"
    )
    assert req.category == "crypto"

    # Invalid category
    with pytest.raises(ValidationError):
        LaunchDiscoveryRequest(
            category="invalid_category",
            timeframe="H1"
        )
