"""
Test SocketClient path traversal protection
Verifies that _validate_input properly blocks path traversal attempts
"""
import sys
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def socket_client():
    """
    Fixture to safely import SocketClient with mocked numpy dependency,
    without polluting sys.modules for other tests.
    """
    # Mock numpy since SocketClient imports it
    mocks = {
        "numpy": MagicMock(),
    }

    # We patch sys.modules to inject our mocks
    with patch.dict(sys.modules, mocks):
        # Ensure we don't use a cached version
        if 'DiscoveryEngine.bridge.socket_client' in sys.modules:
            del sys.modules['DiscoveryEngine.bridge.socket_client']

        from DiscoveryEngine.bridge.socket_client import SocketClient
        yield SocketClient()

        # Cleanup
        if 'DiscoveryEngine.bridge.socket_client' in sys.modules:
            del sys.modules['DiscoveryEngine.bridge.socket_client']


def test_path_traversal_indicators_blocked(socket_client):
    """Test that indicator names with path traversal characters are blocked"""
    suspicious_names = [
        "../secret",
        "..\\secret",
        "/etc/passwd",
        "C:\\Windows\\System32\\calc.exe",
        "normal/../../traversal",
        "indicator..name",  # Suspicious double dot
    ]

    for name in suspicious_names:
        with pytest.raises(ValueError, match=f"Invalid characters|Path traversal"):
            socket_client._validate_input(name, "indicator_name")


def test_valid_indicators_allowed(socket_client):
    """Test that valid indicator names are allowed"""
    valid_names = [
        "RSI",
        "MACD",
        "MyCustomIndicator",
        "Indicator_123",
        "Momentum"
    ]

    for name in valid_names:
        # Should not raise any exception
        socket_client._validate_input(name, "indicator_name")


def test_symbol_validation_stricter(socket_client):
    """Test that symbols also respect the stricter validation"""
    # Symbols shouldn't have slashes or dots usually, but definitely not ..
    suspicious_symbols = [
        "EUR/USD",  # Standard MT5 symbols are EURUSD, blocking "/" is safe
        "../EURUSD"
    ]

    for symbol in suspicious_symbols:
        with pytest.raises(ValueError, match=f"Invalid characters|Path traversal"):
            socket_client._validate_input(symbol, "symbol")


def test_forbidden_characters_blocked(socket_client):
    """Test that all forbidden characters are individually blocked"""
    # Test each forbidden character individually
    forbidden_chars = ["|", "\n", "\r", ",", "\\", "/"]

    for char in forbidden_chars:
        test_input = f"test{char}input"
        with pytest.raises(ValueError, match="Invalid characters"):
            socket_client._validate_input(test_input, "field_name")


def test_double_dot_traversal_blocked(socket_client):
    """Test that double-dot sequences are blocked even with valid chars"""
    test_cases = [
        "test..name",
        "..test",
        "test..",
        "a..b..c",
    ]

    for test_input in test_cases:
        with pytest.raises(ValueError, match="Path traversal"):
            socket_client._validate_input(test_input, "field_name")
