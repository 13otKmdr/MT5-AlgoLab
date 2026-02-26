
import pytest
from pydantic import ValidationError
import sys
import os

# Add parent directory to sys.path to allow importing web
sys.path.append(os.getcwd())

from web.api.strategy import BacktestRequest

def test_backtest_symbol_validation():
    """
    Verify that BacktestRequest REJECTS invalid symbols.
    """
    # Test path traversal
    with pytest.raises(ValidationError) as excinfo:
        BacktestRequest(
            symbol="../../etc/passwd",
            timeframe="H1",
            bars=500
        )
    assert "Symbol contains invalid characters" in str(excinfo.value) or "Symbol must contain only alphanumeric characters" in str(excinfo.value)

    # Test special characters
    with pytest.raises(ValidationError) as excinfo:
        BacktestRequest(
            symbol="EUR$USD",
            timeframe="H1",
            bars=500
        )
    assert "Symbol must contain only alphanumeric characters" in str(excinfo.value)

    # Test valid symbol
    req = BacktestRequest(
        symbol="EURUSD",
        timeframe="H1",
        bars=500
    )
    assert req.symbol == "EURUSD"

    # Test valid symbol with dot
    req = BacktestRequest(
        symbol="BTCF26.sim",
        timeframe="H1",
        bars=500
    )
    assert req.symbol == "BTCF26.sim"

if __name__ == "__main__":
    try:
        test_backtest_symbol_validation()
        print("✅ test_backtest_symbol_validation passed")
    except Exception as e:
        print(f"❌ test_backtest_symbol_validation failed: {e}")
        sys.exit(1)
