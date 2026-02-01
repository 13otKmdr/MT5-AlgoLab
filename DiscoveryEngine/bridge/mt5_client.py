"""
MT5 Client Bridge for Discovery Engine
Uses the official MetaTrader5 Python package

Supports extending MT5 data with historical CSV sources for deeper backtests.
See historical_data_loader.py for data source setup.
"""
import MetaTrader5 as mt5
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging
from DiscoveryEngine.bridge.socket_client import SocketClient
try:
    from DiscoveryEngine.indicators.registry import IndicatorRegistry
except ImportError:
    from indicators.registry import IndicatorRegistry

try:
    from DiscoveryEngine.bridge.historical_data_loader import HistoricalDataLoader
except ImportError:
    HistoricalDataLoader = None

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

    def __init__(self, path: str = None, historical_data_dir: str = None):
        """
        Initialize MT5 Client

        Args:
            path: Optional path to MT5 terminal executable
            historical_data_dir: Optional path to historical CSV data folder
                                 for extending MT5 data (default: data/historical)
        """
        self.path = path
        self._connected = False
        self.socket_client = SocketClient()
        self.custom_handles = {} # id -> (name, symbol, timeframe, params)
        self._next_custom_id = -1
        self._symbol_cache = {}  # Maps requested symbol -> actual broker symbol

        # Initialize historical data loader if available
        self._historical_loader = None
        if HistoricalDataLoader is not None:
            data_dir = historical_data_dir or "data/historical"
            self._historical_loader = HistoricalDataLoader(data_dir)

        # Load plugin registry on init
        try:
            IndicatorRegistry.load_all()
            logger.info(f"Loaded {len(IndicatorRegistry.list_indicators())} indicators from plugins")
        except Exception as e:
            logger.error(f"Failed to load indicator plugins: {e}")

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
        start_pos: int = 0,
        extend_with_historical: bool = False
    ) -> Optional[pd.DataFrame]:
        """
        Get OHLCV price data from MT5

        Args:
            symbol: Trading symbol (e.g., "EURUSD")
            timeframe: Timeframe string (M1, M5, H1, D1, etc.)
            count: Number of bars to retrieve
            start_pos: Starting position (0 = current bar)
            extend_with_historical: If True, prepend historical CSV data
                                    before MT5's earliest available date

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

            # Extend with historical data if requested
            if extend_with_historical and self._historical_loader is not None:
                df = self._historical_loader.extend_mt5_data(df, symbol, timeframe)

            return df

        except Exception as e:
            logger.error(f"Error getting price data: {e}")
            return None

    def get_historical_only(
        self,
        symbol: str,
        timeframe: str = "H1",
        start_date: datetime = None,
        end_date: datetime = None
    ) -> Optional[pd.DataFrame]:
        """
        Get data from historical CSV only (no MT5 connection needed)

        Useful for deep backtests on historical data when MT5 doesn't
        have sufficient history.

        Args:
            symbol: Trading symbol (e.g., "EURUSD")
            timeframe: Timeframe string
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            DataFrame matching MT5 format or None if no CSV data
        """
        if self._historical_loader is None:
            logger.error("Historical data loader not available")
            return None

        return self._historical_loader.load_csv(symbol, timeframe, start_date, end_date)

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
        Tries common suffixes like .sim, m, etc.
        """
        if symbol in self._symbol_cache:
            return self._symbol_cache[symbol]

        # Try exact match first
        if mt5.symbol_select(symbol, True):
            self._symbol_cache[symbol] = symbol
            return symbol

        # Try common broker suffixes
        suffixes = ['.sim', 'm', '.a', '.i', '_SB', '.raw', '.pro']
        for suffix in suffixes:
            test_symbol = symbol + suffix
            if mt5.symbol_select(test_symbol, True):
                logger.info(f"Resolved {symbol} -> {test_symbol}")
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

    def get_indicator_data(
        self,
        symbol: str,
        timeframe: str,
        name: str,
        params: Any,
        count: int,
        extend_with_historical: bool = False
    ) -> Optional[np.ndarray]:
        """
        Get indicator data using Plugin Architecture
        """
        name_up = name.upper()
        
        # Look up plugin class
        IndicatorClass = IndicatorRegistry.get_indicator(name_up)
        
        if IndicatorClass:
            try:
                # Instantiate
                indicator = IndicatorClass()
                
                # Fetch base data for calculations
                df = self.get_price_data(
                    symbol,
                    timeframe,
                    count + 200,
                    extend_with_historical=extend_with_historical
                )  # Increased warmup
                if df is None: return None
                
                # Prepare kwargs (open_p to avoid Python built-in name conflict)
                kwargs = {
                    'open_p': df['open'].values,
                    'high': df['high'].values,
                    'low': df['low'].values,
                    'close': df['close'].values,
                    'volume': df['tick_volume'].values,
                }
                
                # Clean params if necessary
                if isinstance(params, dict):
                    kwargs.update(params)
                
                # Calculate
                data = indicator.calculate(**kwargs)
                
                # Return last 'count' values
                return data[-count:]
                
            except Exception as e:
                logger.error(f"Error executing plugin {name}: {e}")
                import traceback
                logger.error(traceback.format_exc())
                return None
                
        else:
            logger.error(f"Indicator plugin {name_up} not found in registry")
            return None

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()


# Backwards compatibility alias
ZMQClient = MT5Client
