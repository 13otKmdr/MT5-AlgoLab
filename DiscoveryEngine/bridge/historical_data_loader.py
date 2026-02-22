"""
Historical Data Loader - Extends MT5 data with external CSV sources

Supports:
- Dukascopy format (free tick/OHLCV data back to 2003)
- HistData.com format (free 1-min data)
- Generic CSV with time,open,high,low,close,volume columns

Usage:
    loader = HistoricalDataLoader("data/historical")

    # Option 1: Get CSV data only (for deep backtests without MT5)
    df = loader.load_csv("EURUSD", "H1")

    # Option 2: Extend MT5 data with historical CSV
    extended_df = loader.extend_mt5_data(mt5_df, "EURUSD", "H1")
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# =============================================================================
# FTMO Symbol → Historical Data Symbol Mapping
# Maps FTMO futures/sim symbols to the spot symbols we have historical data for
# =============================================================================
FTMO_TO_HISTORICAL_MAP = {
    # Commodities futures → spot data
    'XAUG26': 'XAUUSD',
    'XAUJ26': 'XAGUSD',
    'USOILH26': 'USOIL',
    # Indices futures → ETF proxies (SPY, QQQ, DIA have deep history)
    'US500H26': 'SPY',
    'US100H26': 'QQQ',
    'US30H26': 'DIA',
    # Crypto futures → spot
    'BTCF26': 'BTCUSD',
}


class HistoricalDataLoader:
    """Load and merge historical data from CSV sources"""

    # Expected columns in output (matches MT5Client.get_price_data format)
    REQUIRED_COLUMNS = ['time', 'open', 'high', 'low', 'close', 'tick_volume']

    def __init__(self, data_dir: str = "data/historical"):
        """
        Initialize loader with data directory

        Args:
            data_dir: Path to historical data folder
                      Structure: data_dir/{symbol}_{timeframe}.csv
                      Example: data/historical/EURUSD_H1.csv
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._cache = {}  # symbol_tf -> DataFrame

    def _validate_filename_input(self, value: str, field_name: str):
        """
        Validate that input is a safe filename component and not a path.
        Rejects inputs containing path separators or parent directory references.
        """
        if not value:
            return # Empty value handled elsewhere or acceptable as empty string? No, usually not.

        # Check for path separators
        if '/' in value or '\\' in value:
            logger.error(f"Security: Path traversal attempt detected in {field_name}: {value}")
            raise ValueError(f"Invalid characters in {field_name}. Path separators are not allowed.")

        # Check for directory traversal sequence
        if '..' in value:
            logger.error(f"Security: Path traversal attempt detected in {field_name}: {value}")
            raise ValueError(f"Invalid characters in {field_name}. Directory traversal sequences are not allowed.")

        # Check for null bytes
        if '\0' in value:
            logger.error(f"Security: Null byte detected in {field_name}")
            raise ValueError(f"Invalid characters in {field_name}")

        # Check for parent directory traversal attempt
        if '..' in value:
            logger.error(f"Security: Parent directory traversal attempt detected in {field_name}: {value}")
            raise ValueError(f"Invalid characters in {field_name}. Parent directory traversal attempts are not allowed.")

    def load_csv(
        self,
        symbol: str,
        timeframe: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Optional[pd.DataFrame]:
        """
        Load historical data from CSV file

        Args:
            symbol: Trading symbol (e.g., "EURUSD", "XAUG26.sim", "US500H26.sim")
            timeframe: Timeframe (e.g., "H1", "D1")
            start_date: Optional filter - data from this date
            end_date: Optional filter - data until this date

        Returns:
            DataFrame matching MT5 format or None if not found
        """
        # Validate inputs against path traversal
        self._validate_filename_input(symbol, "symbol")
        self._validate_filename_input(timeframe, "timeframe")

        # Normalize symbol name (remove broker suffixes like .sim)
        clean_symbol = symbol.split('.')[0].upper()

        # Map FTMO futures to historical data symbols
        # E.g., XAUG26 → XAUUSD, US500H26 → SPY
        data_symbol = FTMO_TO_HISTORICAL_MAP.get(clean_symbol, clean_symbol)
        cache_key = f"{data_symbol}_{timeframe}"

        if data_symbol != clean_symbol:
            logger.debug(f"Mapped {clean_symbol} → {data_symbol} for historical data")

        # Check cache first
        if cache_key in self._cache:
            df = self._cache[cache_key].copy()
            return self._filter_dates(df, start_date, end_date)

        # Try to find file using the mapped data symbol
        csv_path = self._find_csv_file(data_symbol, timeframe)
        if csv_path is None:
            if data_symbol != clean_symbol:
                logger.debug(f"No CSV file found for {clean_symbol} (mapped to {data_symbol}) {timeframe}")
            else:
                logger.debug(f"No CSV file found for {data_symbol} {timeframe}")
            return None

        try:
            df = self._parse_csv(csv_path, timeframe)
            if df is not None and len(df) > 0:
                self._cache[cache_key] = df
                logger.info(f"Loaded {len(df)} bars from {csv_path.name}")
                return self._filter_dates(df.copy(), start_date, end_date)
        except Exception as e:
            logger.error(f"Error loading {csv_path}: {e}")

        return None

    def _find_csv_file(self, symbol: str, timeframe: str) -> Optional[Path]:
        """Find CSV file with various naming conventions"""
        patterns = [
            f"{symbol}_{timeframe}.csv",           # EURUSD_H1.csv
            f"{symbol.lower()}_{timeframe}.csv",   # eurusd_H1.csv
            f"{symbol}_{timeframe.lower()}.csv",   # EURUSD_h1.csv
            f"{symbol}{timeframe}.csv",            # EURUSDH1.csv
            f"{symbol}_mt5_{timeframe}.csv",       # EURUSD_mt5_H1.csv
        ]

        for pattern in patterns:
            path = self.data_dir / pattern
            if path.exists():
                return path

        # Also check subdirectories
        for subdir in self.data_dir.iterdir():
            if subdir.is_dir():
                for pattern in patterns:
                    path = subdir / pattern
                    if path.exists():
                        return path

        return None

    def _parse_csv(self, path: Path, timeframe: str) -> Optional[pd.DataFrame]:
        """
        Parse CSV file, auto-detecting format

        Supports:
        - Dukascopy: timestamp,open,high,low,close,volume
        - HistData: Date,Time,Open,High,Low,Close,Volume
        - Generic: time/datetime/date column + OHLCV
        """
        # Try reading with different configurations
        df = None

        # First pass: detect format
        sample = pd.read_csv(path, nrows=5)
        cols_lower = [c.lower() for c in sample.columns]

        # Detect time column
        time_col = None
        for candidate in ['time', 'datetime', 'date', 'timestamp', 'gmt time']:
            if candidate in cols_lower:
                time_col = sample.columns[cols_lower.index(candidate)]
                break

        if time_col is None and len(sample.columns) >= 6:
            # Assume first column is time
            time_col = sample.columns[0]

        # Read full file
        df = pd.read_csv(path)

        # Parse time column and ensure timezone-naive (for comparison with MT5 data)
        df['time'] = pd.to_datetime(df[time_col])
        if df['time'].dt.tz is not None:
            df['time'] = df['time'].dt.tz_localize(None)

        # Map OHLCV columns
        col_map = {}
        for col in df.columns:
            col_l = col.lower()
            if col_l in ['open', 'o']:
                col_map[col] = 'open'
            elif col_l in ['high', 'h']:
                col_map[col] = 'high'
            elif col_l in ['low', 'l']:
                col_map[col] = 'low'
            elif col_l in ['close', 'c']:
                col_map[col] = 'close'
            elif col_l in ['volume', 'vol', 'tick_volume', 'tickvol', 'v']:
                col_map[col] = 'tick_volume'

        df = df.rename(columns=col_map)

        # Ensure required columns exist
        for col in ['open', 'high', 'low', 'close']:
            if col not in df.columns:
                logger.error(f"Missing required column: {col}")
                return None

        # Add missing optional columns with defaults
        if 'tick_volume' not in df.columns:
            df['tick_volume'] = 0
        if 'spread' not in df.columns:
            df['spread'] = 0
        if 'real_volume' not in df.columns:
            df['real_volume'] = 0

        # Select and order columns to match MT5 format
        df = df[['time', 'open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume']]

        # Sort by time ascending
        df = df.sort_values('time').reset_index(drop=True)

        # Remove duplicates
        df = df.drop_duplicates(subset=['time'], keep='last')

        return df

    def _filter_dates(
        self,
        df: pd.DataFrame,
        start_date: Optional[datetime],
        end_date: Optional[datetime]
    ) -> pd.DataFrame:
        """Filter DataFrame by date range"""
        if start_date:
            df = df[df['time'] >= pd.Timestamp(start_date)]
        if end_date:
            df = df[df['time'] <= pd.Timestamp(end_date)]
        return df.reset_index(drop=True)

    def extend_mt5_data(
        self,
        mt5_df: pd.DataFrame,
        symbol: str,
        timeframe: str
    ) -> pd.DataFrame:
        """
        Extend MT5 data with historical CSV data

        Prepends historical data before MT5's earliest timestamp.
        No overlap - CSV data ends where MT5 data begins.

        Args:
            mt5_df: DataFrame from MT5Client.get_price_data()
            symbol: Trading symbol
            timeframe: Timeframe string

        Returns:
            Extended DataFrame (CSV history + MT5 data)
        """
        if mt5_df is None or len(mt5_df) == 0:
            # No MT5 data - try CSV only
            return self.load_csv(symbol, timeframe)

        # Get MT5's earliest timestamp
        mt5_start = mt5_df['time'].min()

        # Load historical data before MT5 start
        historical = self.load_csv(symbol, timeframe, end_date=mt5_start)

        if historical is None or len(historical) == 0:
            logger.debug(f"No historical extension data for {symbol}")
            return mt5_df

        # Remove any overlap (historical should end before MT5 starts)
        historical = historical[historical['time'] < mt5_start]

        if len(historical) == 0:
            return mt5_df

        # Concatenate: historical first, then MT5
        extended = pd.concat([historical, mt5_df], ignore_index=True)

        logger.info(
            f"Extended {symbol} {timeframe}: {len(historical)} historical + "
            f"{len(mt5_df)} MT5 = {len(extended)} total bars"
        )

        return extended

    def list_available(self) -> List[str]:
        """List available symbol/timeframe combinations"""
        available = []

        for csv_file in self.data_dir.rglob("*.csv"):
            # Try to parse filename
            name = csv_file.stem.upper()
            # Common pattern: SYMBOL_TIMEFRAME
            if '_' in name:
                parts = name.split('_')
                if len(parts) >= 2:
                    available.append(f"{parts[0]}_{parts[-1]}")

        return sorted(set(available))

    def get_date_range(self, symbol: str, timeframe: str) -> Optional[tuple]:
        """Get available date range for a symbol/timeframe"""
        df = self.load_csv(symbol, timeframe)
        if df is not None and len(df) > 0:
            return (df['time'].min(), df['time'].max())
        return None


def download_dukascopy_instructions():
    """Print instructions for downloading Dukascopy data"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║           DUKASCOPY HISTORICAL DATA DOWNLOAD                     ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  1. Go to: https://www.dukascopy.com/swiss/english/marketwatch/  ║
║            historical/                                           ║
║                                                                  ║
║  2. Select:                                                      ║
║     - Instrument (e.g., EUR/USD)                                 ║
║     - Period (e.g., Hourly for H1)                               ║
║     - Date range (go back as far as needed)                      ║
║                                                                  ║
║  3. Download CSV and save as:                                    ║
║     data/historical/EURUSD_H1.csv                                ║
║                                                                  ║
║  Alternative: Use duka Python package                            ║
║     pip install duka                                             ║
║     duka EURUSD -s 2010-01-01 -e 2024-01-01 -c H1                ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
    """)


def download_histdata_instructions():
    """Print instructions for downloading HistData data"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║              HISTDATA.COM DATA DOWNLOAD                          ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  1. Go to: https://www.histdata.com/download-free-forex-data/    ║
║                                                                  ║
║  2. Select:                                                      ║
║     - Platform: ASCII (Generic)                                  ║
║     - Timeframe: 1 Minute (then resample to H1/D1)               ║
║     - Pair: e.g., EURUSD                                         ║
║     - Year: Download each year needed                            ║
║                                                                  ║
║  3. Extract and merge yearly files                               ║
║                                                                  ║
║  4. Use resample_m1_to_higher.py to convert to H1/H4/D1          ║
║                                                                  ║
║  Data available from 2000 for major pairs                        ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
    """)
