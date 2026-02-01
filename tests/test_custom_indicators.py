"""
Custom Indicator Registration Test
Tests that custom indicators are properly registered in the IndicatorRegistry.
"""
import sys
import argparse
import logging
import tempfile
import shutil
from pathlib import Path

# Add user site-packages to path for numpy/pandas
user_site = Path.home() / "AppData" / "Roaming" / "Python" / "Python311" / "site-packages"
if user_site.exists():
    sys.path.insert(0, str(user_site))

# Add project root to path
# We need to go up two levels: DiscoveryEngine -> MT5-AlgoLab
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

# Force add DiscoveryEngine to path to allow direct imports of indicators
discovery_dir = project_root / "DiscoveryEngine"
if str(discovery_dir) not in sys.path:
    sys.path.append(str(discovery_dir))

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

try:
    from indicators.registry import IndicatorRegistry
except ImportError:
    # If that fails for some reason, try DiscoveryEngine prefix
    logger.error("Could not import indicators.registry even with DiscoveryEngine in path")
    raise

def create_test_indicator(user_dir):
    """Create a test custom indicator in the user directory"""
    indicator_code = '''
"""Test Custom Indicator for Registration Testing"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from DiscoveryEngine.indicators.base import BaseIndicator
import numpy as np

class TestCustomIndicator(BaseIndicator):
    """Test indicator for registration verification"""

    @property
    def name(self):
        return "TEST_CUSTOM"

    @property
    def type(self):
        return "trigger"

    def calculate(self, open_p, high, low, close, volume, **kwargs):
        """Simple test calculation - returns close price"""
        return close.copy()
'''

    indicator_path = user_dir / "test_custom_indicator.py"
    with open(indicator_path, 'w') as f:
        f.write(indicator_code)

    return indicator_path

def test_registration():
    """Test custom indicator registration in list_indicators()"""
    logger.info("Testing custom indicator registration...")

    # Get the user indicators directory
    user_dir = IndicatorRegistry.USER_INDICATORS_DIR

    # Ensure user directory exists
    try:
        user_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"User indicators directory: {user_dir}")
    except Exception as e:
        logger.error(f"Failed to create user directory: {e}")
        return False

    # Create test indicator
    logger.info("Creating test custom indicator...")
    indicator_path = create_test_indicator(user_dir)
    logger.info(f"Test indicator created at: {indicator_path}")

    # Force reload registry to pick up the new indicator
    logger.info("Reloading indicator registry...")
    try:
        count = IndicatorRegistry.reload()
        logger.info(f"Registry loaded {count} indicators")
    except Exception as e:
        logger.error(f"Failed to reload registry: {e}")
        # Clean up test indicator
        indicator_path.unlink(missing_ok=True)
        return False

    # List all indicators
    logger.info("Listing all registered indicators...")
    indicators = IndicatorRegistry.list_indicators()
    logger.info(f"Total indicators registered: {len(indicators)}")

    # Check if TEST_CUSTOM is in the list
    test_indicator_found = "TEST_CUSTOM" in indicators

    if test_indicator_found:
        print("CUSTOM INDICATOR REGISTRATION: PASSED")
        print(f"TEST_CUSTOM found in registry with {len(indicators)} total indicators")

        # Show some sample indicators
        logger.info("Sample registered indicators:")
        for ind in sorted(indicators)[:10]:
            logger.info(f"  - {ind}")

        success = True
    else:
        print("CUSTOM INDICATOR REGISTRATION: FAILED")
        print(f"TEST_CUSTOM not found in registry")
        print(f"Available indicators: {sorted(indicators)}")
        success = False

    # Clean up test indicator
    logger.info("Cleaning up test indicator...")
    indicator_path.unlink(missing_ok=True)

    # Reload registry to remove test indicator
    IndicatorRegistry.reload()

    return success

def main():
    parser = argparse.ArgumentParser(description="Test Custom Indicator Registration")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose logging")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    success = test_registration()

    if not success:
        sys.exit(1)

    print("\nCustom indicator registration test completed successfully")

if __name__ == "__main__":
    main()
