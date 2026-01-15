"""
ZeroMQ Client Bridge for Discovery Engine
Handles communication with MT5 ZeroMQ Server
"""
import zmq
import json
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ZMQClient:
    """ZeroMQ Client for communicating with MT5 Server"""

    def __init__(self, host: str = "localhost", port: int = 5555, timeout: int = 5000):
        """
        Initialize ZeroMQ Client

        Args:
            host: MT5 server hostname
            port: MT5 server port
            timeout: Request timeout in milliseconds
        """
        self.host = host
        self.port = port
        self.timeout = timeout
        self.context = None
        self.socket = None
        self._connected = False

    def connect(self) -> bool:
        """
        Establish connection to MT5 ZeroMQ Server

        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.context = zmq.Context()
            self.socket = self.context.socket(zmq.REQ)
            self.socket.setsockopt(zmq.RCVTIMEO, self.timeout)
            self.socket.setsockopt(zmq.SNDTIMEO, self.timeout)
            self.socket.setsockopt(zmq.LINGER, 0)

            connection_string = f"tcp://{self.host}:{self.port}"
            self.socket.connect(connection_string)

            # Test connection with heartbeat
            if self.heartbeat():
                self._connected = True
                logger.info(f"Connected to MT5 server at {connection_string}")
                return True
            else:
                logger.error("Connection failed: Heartbeat test unsuccessful")
                return False

        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False

    def disconnect(self):
        """Close ZeroMQ connection"""
        if self.socket:
            self.socket.close()
        if self.context:
            self.context.term()
        self._connected = False
        logger.info("Disconnected from MT5 server")

    def _send_request(self, action: str, payload: Optional[Dict] = None) -> Optional[Dict]:
        """
        Send request to MT5 server and receive response

        Args:
            action: Command action (HEARTBEAT, LOAD_INDICATOR, GET_BUFFER, etc.)
            payload: Command payload data

        Returns:
            Response dictionary or None if error
        """
        if not self._connected:
            logger.error("Not connected to MT5 server")
            return None

        try:
            # Prepare request
            request = {
                "action": action,
                "payload": payload or {}
            }

            # Send request
            self.socket.send_json(request)
            logger.debug(f"Sent request: {action}")

            # Receive response
            response = self.socket.recv_json()
            logger.debug(f"Received response: {response.get('status', 'UNKNOWN')}")

            return response

        except zmq.Again:
            logger.error(f"Request timeout for action: {action}")
            return None
        except Exception as e:
            logger.error(f"Request error: {e}")
            return None

    def heartbeat(self) -> bool:
        """
        Send heartbeat to check server availability

        Returns:
            True if server is alive, False otherwise
        """
        response = self._send_request("HEARTBEAT")
        return response is not None and response.get("status") == "OK"

    def load_indicator(self, indicator_name: str, parameters: List[Any]) -> Optional[int]:
        """
        Load indicator on MT5 chart

        Args:
            indicator_name: Path to indicator (e.g., "NNFX-Strategy\Trend\SuperTrend")
            parameters: List of indicator parameters

        Returns:
            Indicator handle or None if error
        """
        payload = {
            "indicator_name": indicator_name,
            "parameters": parameters
        }

        response = self._send_request("LOAD_INDICATOR", payload)

        if response and response.get("status") == "OK":
            return response.get("data", {}).get("handle")
        return None

    def get_buffer(
        self,
        indicator_name: str,
        parameters: List[Any],
        buffer_index: int = 0,
        count: int = 1000,
        start_pos: int = 0
    ) -> Optional[List[float]]:
        """
        Get indicator buffer data from MT5

        Args:
            indicator_name: Path to indicator
            parameters: List of indicator parameters
            buffer_index: Buffer index to retrieve (0, 1, 2, etc.)
            count: Number of values to retrieve
            start_pos: Starting position (0 = most recent)

        Returns:
            List of buffer values or None if error
        """
        payload = {
            "indicator_name": indicator_name,
            "parameters": parameters,
            "buffer_index": buffer_index,
            "count": count,
            "start_pos": start_pos
        }

        response = self._send_request("GET_BUFFER", payload)

        if response and response.get("status") == "OK":
            return response.get("data", [])
        return None

    def get_price_buffer(
        self,
        symbol: str = None,
        timeframe: str = "H1",
        price_type: str = "CLOSE",
        count: int = 1000,
        start_pos: int = 0
    ) -> Optional[List[float]]:
        """
        Get price data (OHLC) from MT5

        Args:
            symbol: Trading symbol (None = current chart symbol)
            timeframe: Timeframe (M1, M5, H1, D1, etc.)
            price_type: Price type (OPEN, HIGH, LOW, CLOSE)
            count: Number of values to retrieve
            start_pos: Starting position

        Returns:
            List of price values or None if error
        """
        payload = {
            "symbol": symbol,
            "timeframe": timeframe,
            "price_type": price_type,
            "count": count,
            "start_pos": start_pos
        }

        response = self._send_request("GET_PRICE", payload)

        if response and response.get("status") == "OK":
            return response.get("data", [])
        return None

    def reset_chart(self) -> bool:
        """
        Clear all indicators and objects from chart

        Returns:
            True if successful, False otherwise
        """
        response = self._send_request("RESET_CHART")
        return response is not None and response.get("status") == "OK"

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
