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
from lib.symbol_normalizer import SymbolNormalizer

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

        self.custom_handles = {} # id -> (name, symbol, timeframe, params)
        self._next_custom_id = -1
        self._symbol_cache = {}  # Maps requested symbol -> actual broker symbol

        # Initialize symbol normalizer
        config_path = 'config/broker_symbol_mapping.json'
        self.symbol_normalizer = SymbolNormalizer(config_path)
        logger.info("Initialized SymbolNormalizer for broker symbol mapping")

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
            # Resolve symbol to broker's actual name
            actual_symbol = self.resolve_symbol(symbol)
            if actual_symbol is None:
                return None

            rates = mt5.copy_rates_from_pos(actual_symbol, tf, start_pos, count)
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

    def resolve_symbol(self, symbol: str) -> Optional[str]:
        """
        Resolve a symbol name to the broker's actual symbol.
        Uses SymbolNormalizer for broker mapping, with fallback to common suffixes.
        """
        if symbol in self._symbol_cache:
            return self._symbol_cache[symbol]

        # Convert to canonical first (in case input is broker-specific)
        canonical = self.symbol_normalizer.to_canonical(symbol)

        # Convert canonical to broker-specific for default broker (FTMO)
        broker_symbol = self.symbol_normalizer.to_broker(canonical, broker_id='ftmo')

        # Try broker-specific symbol from mapping
        if broker_symbol and broker_symbol != canonical:
            if mt5.symbol_select(broker_symbol, True):
                logger.info(f"Resolved {symbol} -> {broker_symbol} (via SymbolNormalizer)")
                self._symbol_cache[symbol] = broker_symbol
                return broker_symbol

        # Try exact match with original symbol
        if mt5.symbol_select(symbol, True):
            self._symbol_cache[symbol] = symbol
            return symbol

        # Try common broker suffixes as fallback
        suffixes = ['m', '.a', '.i', '_SB', '.raw', '.pro']
        for suffix in suffixes:
            test_symbol = symbol + suffix
            if mt5.symbol_select(test_symbol, True):
                logger.info(f"Resolved {symbol} -> {test_symbol} (fallback)")
                self._symbol_cache[symbol] = test_symbol
                return test_symbol

        logger.error(f"Could not resolve symbol {symbol}")
        self._symbol_cache[symbol] = None
        return None

    def get_account_info(self) -> Optional[Dict]:
        """Get account information"""
        if not self._connected:
            return None
        info = mt5.account_info()
        if info:
            return info._asdict()
        return None

    def open_order(
        self,
        symbol: str,
        direction: int,
        volume: float = 0.01,
        sl: float = None,
        tp: float = None,
        comment: str = "NNFX_Bot"
    ) -> Optional[int]:
        """
        Open a market order

        Args:
            symbol: Trading symbol (e.g., "EURUSD")
            direction: 1 for BUY, -1 for SELL
            volume: Lot size (default 0.01)
            sl: Stop loss price
            tp: Take profit price
            comment: Order comment

        Returns:
            Order ticket number if successful, None otherwise
        """
        if not self._connected:
            logger.error("Not connected to MT5")
            return None

        # Resolve symbol
        actual_symbol = self.resolve_symbol(symbol)
        if actual_symbol is None:
            return None

        # Get symbol info
        symbol_info = mt5.symbol_info(actual_symbol)
        if symbol_info is None:
            logger.error(f"Symbol info not found for {actual_symbol}")
            return None

        if not symbol_info.visible:
            if not mt5.symbol_select(actual_symbol, True):
                logger.error(f"Failed to select symbol {actual_symbol}")
                return None

        # Get current price
        tick = mt5.symbol_info_tick(actual_symbol)
        if tick is None:
            logger.error(f"Failed to get tick for {actual_symbol}")
            return None

        # Determine order type and price
        if direction == 1:
            order_type = mt5.ORDER_TYPE_BUY
            price = tick.ask
        elif direction == -1:
            order_type = mt5.ORDER_TYPE_SELL
            price = tick.bid
        else:
            logger.error(f"Invalid direction: {direction}")
            return None

        # Build request
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": actual_symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "deviation": 20,
            "magic": 123456,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        # Add SL/TP if provided
        if sl is not None:
            request["sl"] = sl
        if tp is not None:
            request["tp"] = tp

        # Send order
        result = mt5.order_send(request)

        if result is None:
            logger.error(f"Order send failed: {mt5.last_error()}")
            return None

        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.retcode} - {result.comment}")
            return None

        logger.info(f"Order executed: {actual_symbol} {'BUY' if direction == 1 else 'SELL'} "
                   f"{volume} lots @ {result.price}, ticket: {result.order}")
        return result.order


    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()


# Backwards compatibility alias
ZMQClient = MT5Client
