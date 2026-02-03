"""
Socket Client for Logic-Link Bridge
Communicates with LogicLink.mq5 EA for custom indicator data
"""
import socket
import logging
import numpy as np
from typing import List, Any, Optional

logger = logging.getLogger(__name__)

class SocketClient:
    """Socket client for MT5 LogicLink bridge"""

    FORBIDDEN_CHARS = ["|", "\n", "\r", ",", "\\", "/"]
    MAX_RESPONSE_SIZE = 50 * 1024 * 1024  # 50MB limit to prevent DoS
    MAX_REQUEST_SIZE = 1 * 1024 * 1024    # 1MB limit for requests

    def __init__(self, host: str = "127.0.0.1", port: int = 5556):
        self.host = host
        self.port = port
        self.sock = None

    def _validate_input(self, value: Any, field_name: str):
        """
        Validates that input does not contain protocol delimiters or path traversal characters.
        Strictly forbids '|', newline characters, commas, slashes, and '..'.
        """
        s_value = str(value)
        if any(char in s_value for char in self.FORBIDDEN_CHARS):
            logger.error(f"Security: Invalid character found in {field_name}")
            raise ValueError(f"Invalid characters in {field_name}: '{s_value}'")

        if ".." in s_value:
            logger.error(f"Security: Path traversal attempt found in {field_name}")
            raise ValueError(f"Path traversal attempt in {field_name}: '{s_value}'")

    def connect(self) -> bool:
        """Connect to the LogicLink server with retries"""
        import time
        import random
        
        max_retries = 5
        for attempt in range(max_retries):
            try:
                self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.sock.settimeout(10.0)  # Increased timeout
                self.sock.connect((self.host, self.port))
                logger.info(f"Connected to LogicLink at {self.host}:{self.port}")
                return True
            except ConnectionRefusedError:
                delay = 1.0 + (attempt * 1.0) + random.uniform(0, 2.0)
                logger.warning(f"Connection refused (attempt {attempt+1}/{max_retries}), retrying in {delay:.1f}s...")
                time.sleep(delay)
                self.sock = None
            except Exception as e:
                logger.error(f"Socket connection error: {e}")
                self.sock = None
                return False
        
        logger.error(f"Failed to connect after {max_retries} attempts")
        return False

    def disconnect(self):
        """Disconnect from the LogicLink server"""
        if self.sock:
            self.sock.close()
            self.sock = None
            logger.info("Disconnected from LogicLink")

    def get_custom_buffer(
        self,
        symbol: str,
        timeframe_minutes: int,
        indicator_name: str,
        buffer_index: int,
        count: int,
        params: List[Any]
    ) -> Optional[np.ndarray]:
        """
        Request custom indicator buffer from LogicLink EA
        """
        # 1. Validate inputs to prevent protocol injection
        self._validate_input(symbol, "symbol")
        self._validate_input(indicator_name, "indicator_name")

        # 2. Validate Integers
        try:
            timeframe_minutes = int(timeframe_minutes)
            buffer_index = int(buffer_index)
            count = int(count)
        except ValueError:
            logger.error("Security: Non-integer value for numeric field")
            raise ValueError("timeframe_minutes, buffer_index, and count must be integers")

        # 3. Validate Params and prepare safe strings
        safe_params = []
        for i, p in enumerate(params):
            self._validate_input(p, f"param[{i}]")
            safe_params.append(str(p))

        if not self.sock:
            if not self.connect():
                return None

        # Format: GET_CUSTOM|SYMBOL|PERIOD|NAME|BUFFER|COUNT|PARAM1,PARAM2,...
        params_str = ",".join(safe_params)
        request = f"GET_CUSTOM|{symbol}|{timeframe_minutes}|{indicator_name}|{buffer_index}|{count}|{params_str}"
        
        # Check request size
        if len(request) > self.MAX_REQUEST_SIZE:
            logger.error(f"Security: Request size ({len(request)} bytes) exceeds limit ({self.MAX_REQUEST_SIZE} bytes)")
            raise ValueError(f"Request too large: {len(request)} bytes")

        try:
            self.sock.sendall(request.encode('utf-8'))
            
            # Receive response (using a large buffer for data)
            # Response format: OK|val1,val2,val3... or ERROR|MSG
            data = b""
            while True:
                chunk = self.sock.recv(65536)
                if not chunk:
                    break
                data += chunk

                # Security: Prevent DoS via memory exhaustion
                if len(data) > self.MAX_RESPONSE_SIZE:
                    logger.error(f"Security: Response size exceeds limit ({self.MAX_RESPONSE_SIZE} bytes)")
                    raise BufferError(f"Response too large, exceeding {self.MAX_RESPONSE_SIZE} bytes")

                if b"\x00" in chunk or len(chunk) < 65536: # Simple check for end of stream if EA closes or sends all
                    # Note: In MQL5 SocketWrite might not send null terminator unless we add it
                    # For simplicity, we assume we get enough data or timeout
                    break
            
            response = data.decode('utf-8').strip('\x00')
            if response.startswith("OK|"):
                values_str = response[3:].split(',')
                return np.array([float(v) for v in values_str if v], dtype=np.float64)
            else:
                logger.error(f"LogicLink error: {response}")
                return None
                
        except Exception as e:
            logger.error(f"Socket communication error: {e}")
            self.disconnect()
            return None
