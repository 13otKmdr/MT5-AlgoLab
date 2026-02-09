import pytest
from pydantic import ValidationError
from web.api.discovery import LaunchDiscoveryRequest

def test_valid_category_and_symbol():
    """Test valid inputs for category and symbol."""
    req = LaunchDiscoveryRequest(
        category="crypto",
        timeframe="H1"
    )
    assert req.category == "crypto"

    req = LaunchDiscoveryRequest(
        symbol="BTCF26.sim",
        timeframe="H1"
    )
    assert req.symbol == "BTCF26.sim"

def test_invalid_category():
    """Test that invalid category raises ValidationError."""
    with pytest.raises(ValidationError) as excinfo:
        LaunchDiscoveryRequest(
            category="invalid_category",
            timeframe="H1"
        )
    assert "Invalid category" in str(excinfo.value)

def test_invalid_symbol_path_traversal():
    """Test that path traversal characters in symbol raise ValidationError."""
    with pytest.raises(ValidationError) as excinfo:
        LaunchDiscoveryRequest(
            symbol="../etc/passwd",
            timeframe="H1"
        )
    assert "Invalid symbol" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        LaunchDiscoveryRequest(
            symbol="..\\windows\\system32",
            timeframe="H1"
        )
    assert "Invalid symbol" in str(excinfo.value)

def test_invalid_symbol_command_injection():
    """Test that command injection characters in symbol raise ValidationError."""
    with pytest.raises(ValidationError) as excinfo:
        LaunchDiscoveryRequest(
            symbol="; rm -rf /",
            timeframe="H1"
        )
    assert "Invalid symbol" in str(excinfo.value)

    with pytest.raises(ValidationError) as excinfo:
        LaunchDiscoveryRequest(
            symbol="symbol | whoami",
            timeframe="H1"
        )
    assert "Invalid symbol" in str(excinfo.value)

def test_valid_symbol_variants():
    """Test valid symbol variants."""
    valid_symbols = [
        "EURUSD",
        "BTCF26.sim",
        "US30_H1",
        "Symbol.With.Dots",
        "Symbol_With_Underscores"
    ]
    for sym in valid_symbols:
        req = LaunchDiscoveryRequest(symbol=sym, timeframe="H1")
        assert req.symbol == sym
