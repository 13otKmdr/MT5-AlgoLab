
import pytest
from pydantic import ValidationError
import sys
import os

# Add parent directory to sys.path to allow importing web
sys.path.append(os.getcwd())

from web.api.discovery import LaunchDiscoveryRequest

def test_timeframe_validation_fixed():
    """
    Verify that LaunchDiscoveryRequest now REJECTS invalid timeframes.
    """
    invalid_timeframe = "INVALID_TIMEFRAME"

    with pytest.raises(ValidationError) as excinfo:
        LaunchDiscoveryRequest(
            category="crypto",
            timeframe=invalid_timeframe
        )

    print(f"Caught expected ValidationError: {excinfo.value}")

if __name__ == "__main__":
    test_timeframe_validation_fixed()
