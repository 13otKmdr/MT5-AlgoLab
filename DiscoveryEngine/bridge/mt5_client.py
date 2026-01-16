"""
MT5 Client Bridge for Discovery Engine
Uses the official MetaTrader5 Python package
"""
import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging
from bridge.socket_client import SocketClient

logger = logging.getLogger(__name__)

# Timeframe mapping
TIMEFRAMES = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
    "W1": mt5.TIMEFRAME_W1,
    "MN1": mt5.TIMEFRAME_MN1,
}

TIMEFRAME_MINUTES = {
    "M1": 1, "M5": 5, "M15": 15, "M30": 30,
    "H1": 60, "H4": 240, "D1": 1440,
    "W1": 10080, "MN1": 43200
}


class MT5Client:
    """MetaTrader5 Client using official Python package"""

    def __init__(self, path: str = None):
        """
        Initialize MT5 Client

        Args:
            path: Optional path to MT5 terminal executable
        """
        self.path = path
        self._connected = False
        self.socket_client = SocketClient()
        self.custom_handles = {} # id -> (name, symbol, timeframe, params)
        self._next_custom_id = -1

    def connect(self) -> bool:
        """
        Initialize connection to MT5 terminal

        Returns:
            True if connection successful, False otherwise
        """
        try:
            if self.path:
                initialized = mt5.initialize(path=self.path)
            else:
                initialized = mt5.initialize()

            if not initialized:
                error = mt5.last_error()
                logger.error(f"MT5 initialization failed: {error}")
                return False

            self._connected = True
            terminal_info = mt5.terminal_info()
            logger.info(f"Connected to MT5: {terminal_info.name} (Build {terminal_info.build})")
            return True

        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False

    def disconnect(self):
        """Shutdown MT5 connection"""
        mt5.shutdown()
        self.socket_client.disconnect()
        self._connected = False
        logger.info("Disconnected from MT5")

    @property
    def is_connected(self) -> bool:
        """Check if connected to MT5"""
        return self._connected and mt5.terminal_info() is not None

    def heartbeat(self) -> bool:
        """
        Check MT5 terminal health

        Returns:
            True if terminal is responsive
        """
        try:
            info = mt5.terminal_info()
            return info is not None
        except Exception:
            return False

    def get_price_data(
        self,
        symbol: str,
        timeframe: str = "H1",
        count: int = 1000,
        start_pos: int = 0
    ) -> Optional[pd.DataFrame]:
        """
        Get OHLCV price data from MT5

        Args:
            symbol: Trading symbol (e.g., "EURUSD")
            timeframe: Timeframe string (M1, M5, H1, D1, etc.)
            count: Number of bars to retrieve
            start_pos: Starting position (0 = current bar)

        Returns:
            DataFrame with columns: time, open, high, low, close, tick_volume, spread, real_volume
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return None

        tf = TIMEFRAMES.get(timeframe.upper())
        if tf is None:
            logger.error(f"Invalid timeframe: {timeframe}")
            return None

        try:
            rates = mt5.copy_rates_from_pos(symbol, tf, start_pos, count)
            if rates is None or len(rates) == 0:
                error = mt5.last_error()
                logger.error(f"Failed to get rates for {symbol}: {error}")
                return None

            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            return df

        except Exception as e:
            logger.error(f"Error getting price data: {e}")
            return None

    def get_close_prices(
        self,
        symbol: str,
        timeframe: str = "H1",
        count: int = 1000,
        start_pos: int = 0
    ) -> Optional[np.ndarray]:
        """
        Get close price array

        Args:
            symbol: Trading symbol
            timeframe: Timeframe string
            count: Number of values
            start_pos: Starting position

        Returns:
            NumPy array of close prices
        """
        df = self.get_price_data(symbol, timeframe, count, start_pos)
        if df is not None:
            return df['close'].values
        return None

    def get_symbols(self) -> List[str]:
        """Get list of available symbols"""
        if not self._connected:
            return []
        symbols = mt5.symbols_get()
        return [s.name for s in symbols] if symbols else []

    def get_account_info(self) -> Optional[Dict]:
        """Get account information"""
        if not self._connected:
            return None
        info = mt5.account_info()
        if info:
            return info._asdict()
        return None

    def get_indicator_handle(
        self,
        indicator_type: str,
        symbol: str,
        timeframe: str,
        params: List[Any]
    ) -> Optional[int]:
        """
        Create a handle for a built-in MT5 indicator

        Args:
            indicator_type: Name of indicator (RSI, MACD, etc.)
            symbol: Trading symbol
            timeframe: Timeframe string
            params: List of numeric parameters

        Returns:
            Indicator handle (int) or None if failed
        """
        if not self._connected:
            return None

        tf = TIMEFRAMES.get(timeframe.upper())
        if tf is None:
            return None

        try:
            handle = -1
            itype = indicator_type.upper()
            
            if itype == "RSI":
                period = params[0] if params else 14
                handle = mt5.iRSI(symbol, tf, period)
            elif itype == "MACD":
                fast, slow, signal = params if len(params) >= 3 else (12, 26, 9)
                handle = mt5.iMACD(symbol, tf, fast, slow, signal, mt5.PRICE_CLOSE)
            elif itype == "STOCHASTIC":
                k, d, slow = params if len(params) >= 3 else (5, 3, 3)
                handle = mt5.iStochastic(symbol, tf, k, d, slow, mt5.MODE_SMA, mt5.STO_LOWHIGH)
            elif itype == "ADX":
                period = params[0] if params else 14
                handle = mt5.iADX(symbol, tf, period)
            elif itype == "BANDS":
                period, dev = params[:2] if len(params) >= 2 else (20, 2.0)
                handle = mt5.iBands(symbol, tf, period, 0, dev, mt5.PRICE_CLOSE)
            elif itype == "ATR":
                period = params[0] if params else 14
                handle = mt5.iATR(symbol, tf, period)
            elif itype == "CCI":
                period = params[0] if params else 14
                handle = mt5.iCCI(symbol, tf, period, mt5.PRICE_CLOSE)
            elif itype == "MA":
                period, method = params[:2] if len(params) >= 2 else (14, mt5.MODE_SMA)
                handle = mt5.iMA(symbol, tf, period, 0, method, mt5.PRICE_CLOSE)
            else:
                # Use SocketClient for custom indicators
                logger.info(f"Using LogicLink bridge for: {indicator_type}")
                custom_id = self._next_custom_id
                self.custom_handles[custom_id] = (indicator_type, symbol, timeframe, params)
                self._next_custom_id -= 1
                return custom_id

            if handle == -1 or handle is None:
                error = mt5.last_error()
                logger.error(f"Failed to create handle for {indicator_type} on {symbol}: {error}")
                return None

            return handle
        except Exception as e:
            logger.error(f"Error creating indicator handle: {e}")
            return None

    def get_indicator_buffer(
        self,
        handle: int,
        buffer_index: int = 0,
        count: int = 1000,
        start_pos: int = 0
    ) -> Optional[np.ndarray]:
        """
        Get buffer data from an MT5 indicator handle

        Args:
            handle: Indicator handle from get_indicator_handle
            buffer_index: Index of the buffer to copy
            count: Number of values to copy
            start_pos: Starting position

        Returns:
            NumPy array of values or None if failed
        """
        if not self._connected or handle is None:
            return None

        # Custom handles are negative
        if handle < 0:
            info = self.custom_handles.get(handle)
            if not info:
                return None
            
            name, symbol, tf_str, params = info
            tf_mins = TIMEFRAME_MINUTES.get(tf_str.upper(), 60)
            
            return self.socket_client.get_custom_buffer(
                symbol=symbol,
                timeframe_minutes=tf_mins,
                indicator_name=name,
                buffer_index=buffer_index,
                count=count,
                params=params
            )

        try:
            # copy_buffer returns a numpy array of float64
            data = mt5.copy_buffer_from_pos(handle, buffer_index, start_pos, count)
            if data is None or len(data) == 0:
                error = mt5.last_error()
                logger.error(f"Failed to copy buffer for handle {handle}: {error}")
                return None
            return data
        except Exception as e:
            logger.error(f"Error copying indicator buffer: {e}")
            return None

    def release_handle(self, handle: int):
        """Release an indicator handle to free memory"""
        if handle is not None and handle > 0:
            mt5.indicator_release(handle)
        elif handle is not None and handle < 0:
            if handle in self.custom_handles:
                del self.custom_handles[handle]

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()


# Backwards compatibility alias
ZMQClient = MT5Client
