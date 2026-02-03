import sys
import pytest
from unittest.mock import MagicMock, patch, ANY

@pytest.fixture
def socket_client():
    """
    Fixture to safely import SocketClient with mocked numpy dependency.
    """
    mocks = {
        "numpy": MagicMock(),
    }

    with patch.dict(sys.modules, mocks):
        # Force reload to apply mocks
        if 'DiscoveryEngine.bridge.socket_client' in sys.modules:
            del sys.modules['DiscoveryEngine.bridge.socket_client']

        from DiscoveryEngine.bridge.socket_client import SocketClient
        client = SocketClient()

        # Mock the socket object directly
        client.sock = MagicMock()

        yield client

        # Cleanup
        if 'DiscoveryEngine.bridge.socket_client' in sys.modules:
            del sys.modules['DiscoveryEngine.bridge.socket_client']

@pytest.fixture
def mock_logger():
    with patch('DiscoveryEngine.bridge.socket_client.logger') as mock:
        yield mock

def test_request_too_large(socket_client):
    """Test that requests exceeding MAX_REQUEST_SIZE are rejected"""
    # Reduce limit for testing
    socket_client.MAX_REQUEST_SIZE = 100

    # Create a long parameter string
    long_param = "a" * 200

    with pytest.raises(ValueError, match="Request too large"):
        socket_client.get_custom_buffer(
            symbol="EURUSD",
            timeframe_minutes=60,
            indicator_name="Test",
            buffer_index=0,
            count=100,
            params=[long_param]
        )

def test_response_too_large(socket_client, mock_logger):
    """Test that responses exceeding MAX_RESPONSE_SIZE are caught and logged"""
    # Reduce limit for testing
    socket_client.MAX_RESPONSE_SIZE = 100

    # Mock sendall to do nothing
    socket_client.sock.sendall.return_value = None

    # Mock recv to return a large chunk
    # 150 bytes > 100 bytes
    large_chunk = b"a" * 150
    socket_client.sock.recv.side_effect = [large_chunk, b""]

    # The method catches exceptions and returns None
    result = socket_client.get_custom_buffer(
        symbol="EURUSD",
        timeframe_minutes=60,
        indicator_name="Test",
        buffer_index=0,
        count=100,
        params=[]
    )

    assert result is None

    # Verify the specific security error was logged
    mock_logger.error.assert_any_call(f"Security: Response size exceeds limit ({socket_client.MAX_RESPONSE_SIZE} bytes)")

def test_response_accumulation_too_large(socket_client, mock_logger):
    """Test that accumulated responses exceeding MAX_RESPONSE_SIZE are caught"""
    # Set limit
    socket_client.MAX_RESPONSE_SIZE = 70000

    # Mock sendall
    socket_client.sock.sendall.return_value = None

    # To test accumulation, we need the first chunk to NOT trigger the "break" condition
    # The break condition is: b"\x00" in chunk or len(chunk) < 65536
    # So we need a chunk of exactly 65536 bytes (and no nulls)

    chunk1 = b"a" * 65536
    chunk2 = b"b" * 10000 # Total 75536 > 70000

    socket_client.sock.recv.side_effect = [chunk1, chunk2, b""]

    result = socket_client.get_custom_buffer(
        symbol="EURUSD",
        timeframe_minutes=60,
        indicator_name="Test",
        buffer_index=0,
        count=100,
        params=[]
    )

    assert result is None

    # Verify the specific security error was logged
    mock_logger.error.assert_any_call(f"Security: Response size exceeds limit ({socket_client.MAX_RESPONSE_SIZE} bytes)")
