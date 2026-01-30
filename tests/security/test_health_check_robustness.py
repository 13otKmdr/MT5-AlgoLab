import sys
import pytest
from unittest.mock import patch, MagicMock
import logging
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_health_check_no_name_error():
    """
    Verify that DiscoveryEngine/health_check.py does not crash with NameError
    when dependencies (MetaTrader5) are missing.
    """

    # Path to the script
    script_path = PROJECT_ROOT / "DiscoveryEngine" / "health_check.py"

    # Read the script content
    with open(script_path, 'r') as f:
        script_content = f.read()

    # Mock MetaTrader5 being missing by setting it to None in sys.modules
    # This causes 'import MetaTrader5' to raise ModuleNotFoundError
    with patch.dict(sys.modules, {'MetaTrader5': None}):

        # Also ensure bridge.mt5_client is not cached
        modules_to_remove = [k for k in sys.modules if 'bridge.mt5_client' in k]
        for m in modules_to_remove:
            del sys.modules[m]

        # Mock logging to capture output and prevent spam
        with patch('logging.getLogger') as mock_get_logger:
            mock_logger = mock_get_logger.return_value

            # We expect ModuleNotFoundError (or ImportError), but NOT NameError
            try:
                # We use exec to run the script in the current process
                exec(script_content, {'__name__': '__main__', '__file__': str(script_path)})

            except (ModuleNotFoundError, ImportError):
                # This is expected behavior when dependency is missing
                # Check that logger.error was called
                mock_logger.error.assert_called()
                args, _ = mock_logger.error.call_args
                assert "Could not import bridge.mt5_client" in args[0]

            except NameError as e:
                pytest.fail(f"Caught NameError: {e} - logic bug in error handler!")
            except SystemExit:
                # Script might exit if it catches the error (current implementation raises)
                pass
            except Exception as e:
                # If we get here, something else broke, but as long as it's not NameError
                # and related to the import failure, it's arguably "ok" for this specific test
                # but let's print it.
                print(f"Caught unexpected error: {type(e).__name__}: {e}")
                # If it's a syntax error or something unrelated, fail
                if not isinstance(e, (ModuleNotFoundError, ImportError)):
                     pytest.fail(f"Unexpected exception type: {type(e).__name__}")
