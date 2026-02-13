
from pydantic import ValidationError
import sys
import os

# Add parent directory to sys.path to allow importing web
sys.path.append(os.getcwd())

from web.api.discovery import LaunchDiscoveryRequest

def test_launch_discovery_request_validation():
    print("Testing LaunchDiscoveryRequest validation...")

    # Valid request
    try:
        req = LaunchDiscoveryRequest(
            symbol="EURUSD",
            timeframe="H1"
        )
        print("PASS: Valid symbol accepted")
    except Exception as e:
        print(f"FAIL: Valid symbol rejected: {e}")

    # Invalid symbol with path traversal
    try:
        LaunchDiscoveryRequest(
            symbol="../../etc/passwd",
            timeframe="H1"
        )
        print("FAIL: Path traversal symbol was accepted")
    except ValidationError:
        print("PASS: Path traversal symbol was rejected")
    except Exception as e:
        print(f"FAIL: Unexpected exception: {e}")

    # Invalid symbol with special characters
    try:
        LaunchDiscoveryRequest(
            symbol="EUR/USD",
            timeframe="H1"
        )
        print("FAIL: Symbol with slash was accepted")
    except ValidationError:
        print("PASS: Symbol with slash was rejected")
    except Exception as e:
        print(f"FAIL: Unexpected exception: {e}")

    # Valid category
    try:
        req = LaunchDiscoveryRequest(
            category="crypto",
            timeframe="H1"
        )
        print("PASS: Valid category accepted")
    except Exception as e:
        print(f"FAIL: Valid category rejected: {e}")

    # Invalid category
    try:
        LaunchDiscoveryRequest(
            category="invalid_category",
            timeframe="H1"
        )
        print("FAIL: Invalid category was accepted")
    except ValidationError:
        print("PASS: Invalid category was rejected")
    except Exception as e:
        print(f"FAIL: Unexpected exception: {e}")

if __name__ == "__main__":
    test_launch_discovery_request_validation()
