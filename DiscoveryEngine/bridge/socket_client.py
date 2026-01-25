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
    
    def __init__(self, host: str = "127.0.0.1", port: int = 5556):
        self.host = host
        self.port = port
        self.sock = None

    def _validate_input(self, value: Any, field_name: str):
        """Validates that input does not contain protocol delimiters"""
        if not isinstance(value, str):
            return

        forbidden = ["|", "\n", "\r", ","]
        if any(char in value for char in forbidden):
            raise ValueError(f"Invalid characters in {field_name}: '{value}'")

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

    def _validate_input(self, value: Any, field_name: str):
        """Validates that input does not contain protocol delimiters."""
        s_value = str(value)
        if any(char in s_value for char in ['|', '\n', '\r']):
            raise ValueError(f"Invalid characters in {field_name}: {s_value}")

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
        # Validate inputs to prevent protocol injection
        self._validate_input(symbol, "symbol")
        self._validate_input(indicator_name, "indicator_name")
        for p in params:
            self._validate_input(p, "parameters")
        # Security Validation: Prevent Protocol Injection
        forbidden_chars = ['|', '\n', '\r']

        # 1. Validate Strings
        for char in forbidden_chars:
            if char in symbol:
                logger.error(f"Security: Invalid character '{char}' in symbol")
                raise ValueError(f"Invalid symbol: contains forbidden character '{char}'")
            if char in indicator_name:
                logger.error(f"Security: Invalid character '{char}' in indicator_name")
                raise ValueError(f"Invalid indicator_name: contains forbidden character '{char}'")

        # 2. Validate Integers
        try:
            timeframe_minutes = int(timeframe_minutes)
            buffer_index = int(buffer_index)
            count = int(count)
        except ValueError:
            logger.error("Security: Non-integer value for numeric field")
            raise ValueError("timeframe_minutes, buffer_index, and count must be integers")

        # 3. Validate Params
        safe_params = []
        for p in params:
            p_str = str(p)
            for char in forbidden_chars:
                if char in p_str:
                    logger.error(f"Security: Invalid character '{char}' in parameter")
                    raise ValueError(f"Invalid parameter: contains forbidden character '{char}'")
            safe_params.append(p_str)

        if not self.sock:
            if not self.connect():
                return None

        # Validate inputs to prevent protocol injection
        self._validate_input(symbol, "symbol")
        self._validate_input(indicator_name, "indicator_name")
        for i, param in enumerate(params):
            self._validate_input(str(param), f"param[{i}]")

        # Format: GET_CUSTOM|SYMBOL|PERIOD|NAME|BUFFER|COUNT|PARAM1,PARAM2,...
        params_str = ",".join(safe_params)
        request = f"GET_CUSTOM|{symbol}|{timeframe_minutes}|{indicator_name}|{buffer_index}|{count}|{params_str}"
        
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
