#!/usr/bin/env python3
"""
Download historical data for extended backtesting

Uses yfinance for reliable data access. Supports all FTMO symbol categories.

Usage:
    # Download all FTMO symbols (forex, commodities, indices, crypto)
    python execution/download_historical_data.py --ftmo --timeframe D1

    # Download specific category
    python execution/download_historical_data.py --category spot_fx_tier1 --timeframe H1

    # Download single pair
    python execution/download_historical_data.py --symbol EURUSD --timeframe H1

    # Download multiple pairs
    python execution/download_historical_data.py --symbols EURUSD,GBPUSD,USDJPY --timeframe H1

    # Specify years of history
    python execution/download_historical_data.py --ftmo --timeframe D1 --years 15
"""

import argparse
import yfinance as yf
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# =============================================================================
# FTMO SYMBOL CATEGORIES (from ftmo_symbols.md)
# =============================================================================

# Commodities - FTMO futures → Spot equivalents for historical data
COMMODITIES_FTMO = ['XAUG26.sim', 'XAUJ26.sim', 'USOILH26.sim']
COMMODITIES_SPOT = ['XAUUSD', 'XAGUSD', 'USOIL']  # Spot equivalents

# Indices - FTMO futures → ETF/Spot equivalents
INDICES_FTMO = ['US500H26.sim', 'US100H26.sim', 'US30H26.sim']
INDICES_SPOT = ['SPY', 'QQQ', 'DIA']  # ETF proxies with deep history

# Crypto
CRYPTO_FTMO = ['BTCF26.sim']
CRYPTO_SPOT = ['BTCUSD']

# Spot FX Tier 1 (no JPY pairs - lower volatility)
SPOT_FX_TIER1 = [
    'EURUSD', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD', 'AUDCAD',
    'USDSEK', 'AUDCHF', 'CADCHF', 'EURAUD', 'EURCAD', 'EURCHF',
    'EURNZD', 'EURSEK', 'NZDCAD', 'NZDCHF'
]

# Spot FX Tier 2 (JPY pairs and GBP crosses)
SPOT_FX_TIER2 = [
    'USDJPY', 'GBPUSD', 'EURJPY', 'GBPJPY', 'EURGBP', 'USDSGD',
    'USDPLN', 'USDHUF', 'USDCZK', 'USDCNH', 'AUDJPY', 'AUDNZD',
    'CADJPY', 'CHFJPY', 'EURCZK', 'EURHUF', 'EURPLN', 'GBPAUD',
    'GBPCAD', 'GBPCHF'
]

# Spot FX Tier 3
SPOT_FX_TIER3 = ['EURNOK', 'USDZAR', 'USDNOK']

# Spot FX Tier 4
SPOT_FX_TIER4 = ['USDMXN']

# Legacy groupings for backwards compatibility
MAJOR_PAIRS = ['EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF', 'AUDUSD', 'USDCAD', 'NZDUSD']
CROSS_PAIRS = ['EURGBP', 'EURJPY', 'GBPJPY', 'AUDJPY', 'EURAUD', 'EURCHF', 'GBPCHF', 'CADJPY']

# Category mapping
CATEGORY_SYMBOLS = {
    'commodities': COMMODITIES_SPOT,
    'indices': INDICES_SPOT,
    'crypto': CRYPTO_SPOT,
    'spot_fx_tier1': SPOT_FX_TIER1,
    'spot_fx_tier2': SPOT_FX_TIER2,
    'spot_fx_tier3': SPOT_FX_TIER3,
    'spot_fx_tier4': SPOT_FX_TIER4,
    'majors': MAJOR_PAIRS,
    'crosses': CROSS_PAIRS,
}

# FTMO symbol → Spot symbol mapping (for discovery pipeline integration)
FTMO_TO_SPOT_MAP = {
    # Commodities futures → spot
    'XAUG26.sim': 'XAUUSD',
    'XAUJ26.sim': 'XAGUSD',
    'USOILH26.sim': 'USOIL',
    # Indices futures → ETF proxies
    'US500H26.sim': 'SPY',
    'US100H26.sim': 'QQQ',
    'US30H26.sim': 'DIA',
    # Crypto futures → spot
    'BTCF26.sim': 'BTCUSD',
    # Spot FX with .sim suffix → base symbol
    **{f"{sym}.sim": sym for sym in SPOT_FX_TIER1 + SPOT_FX_TIER2 + SPOT_FX_TIER3 + SPOT_FX_TIER4}
}

# Timeframe mapping: MT5 -> yfinance interval
YFINANCE_INTERVALS = {
    'M1': '1m',    # Only 7 days of history
    'M5': '5m',    # Only 60 days
    'M15': '15m',  # Only 60 days
    'M30': '30m',  # Only 60 days
    'H1': '1h',    # Full history available
    'H4': '1h',    # Will resample from 1h
    'D1': '1d',    # Full history
    'W1': '1wk',   # Full history
}


def validate_filename_input(value: str, field_name: str):
    """
    Validate that input is a safe filename component and not a path.
    Rejects inputs containing path separators or parent directory references.
    """
    if not value:
        return

    # Check for path separators
    if '/' in value or '\\' in value:
        logger.error(f"Security: Path traversal attempt detected in {field_name}: {value}")
        raise ValueError(f"Invalid characters in {field_name}. Path separators are not allowed.")

    # Check for null bytes
    if '\0' in value:
        logger.error(f"Security: Null byte detected in {field_name}")
        raise ValueError(f"Invalid characters in {field_name}")

    # Check for parent directory references
    if ".." in value:
        logger.error(f"Security: Path traversal attempt detected in {field_name}: {value}")
        raise ValueError(f"Invalid characters in {field_name}. Parent directory references are not allowed.")


def get_yf_ticker(symbol: str) -> str:
    """Convert MT5 symbol to Yahoo Finance ticker"""
    # Strip .sim suffix if present
    clean_symbol = symbol.replace('.sim', '')

    # Commodities
    if clean_symbol in ['XAUUSD', 'XAUG26', 'XAUJ26']:
        return 'GC=F'  # Gold futures (continuous)
    if clean_symbol in ['XAGUSD']:
        return 'SI=F'  # Silver futures
    if clean_symbol in ['USOIL', 'USOILH26']:
        return 'CL=F'  # Crude oil futures (continuous)

    # Indices (ETF proxies with deep history)
    if clean_symbol in ['SPY', 'US500H26', 'US500']:
        return 'SPY'  # S&P 500 ETF
    if clean_symbol in ['QQQ', 'US100H26', 'US100']:
        return 'QQQ'  # Nasdaq 100 ETF
    if clean_symbol in ['DIA', 'US30H26', 'US30']:
        return 'DIA'  # Dow Jones ETF

    # Crypto
    if clean_symbol in ['BTCUSD', 'BTCF26']:
        return 'BTC-USD'
    if clean_symbol in ['ETHUSD']:
        return 'ETH-USD'

    # Standard forex pairs (6 letters, all alpha)
    if len(clean_symbol) == 6 and clean_symbol.isalpha():
        return f"{clean_symbol}=X"

    # Fallback
    return f"{clean_symbol}=X"


def download_symbol(symbol: str, timeframe: str, years: int, output_dir: Path) -> bool:
    """Download historical data for a single symbol"""

    # Validate inputs to prevent path traversal
    try:
        validate_filename_input(symbol, "symbol")
        validate_filename_input(timeframe, "timeframe")
    except ValueError as e:
        logger.error(f"Validation error for {symbol}: {e}")
        return False

    ticker = get_yf_ticker(symbol)
    yf_interval = YFINANCE_INTERVALS.get(timeframe, '1h')

    logger.info(f"Downloading {symbol} ({ticker}) {timeframe}...")

    # Calculate date range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=years * 365)

    # For intraday, yfinance has limits
    if yf_interval in ['1m']:
        start_date = end_date - timedelta(days=7)
        logger.warning(f"  Note: 1m data limited to 7 days")
    elif yf_interval in ['5m', '15m', '30m']:
        start_date = end_date - timedelta(days=60)
        logger.warning(f"  Note: {yf_interval} data limited to 60 days")
    elif yf_interval == '1h':
        # 1h can go back ~730 days with some limitations
        start_date = max(start_date, end_date - timedelta(days=729))

    try:
        # Download data
        data = yf.download(
            ticker,
            start=start_date,
            end=end_date,
            interval=yf_interval,
            progress=False,
            auto_adjust=True
        )

        if data.empty:
            logger.warning(f"  No data returned for {symbol}")
            return False

        # Flatten multi-index columns if present
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        # Rename columns to MT5 format
        data = data.rename(columns={
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'tick_volume'
        })

        # Reset index to get time column
        data = data.reset_index()
        data = data.rename(columns={'Datetime': 'time', 'Date': 'time'})

        # Resample to H4 if needed
        if timeframe == 'H4' and yf_interval == '1h':
            data = data.set_index('time')
            data = data.resample('4H').agg({
                'open': 'first',
                'high': 'max',
                'low': 'min',
                'close': 'last',
                'tick_volume': 'sum'
            }).dropna().reset_index()
            logger.info(f"  Resampled to H4: {len(data)} bars")

        # Add missing columns
        if 'tick_volume' not in data.columns:
            data['tick_volume'] = 0
        data['spread'] = 0
        data['real_volume'] = 0

        # Select final columns
        data = data[['time', 'open', 'high', 'low', 'close', 'tick_volume', 'spread', 'real_volume']]

        # Remove any NaN rows
        data = data.dropna()

        # Save to CSV
        output_file = output_dir / f"{symbol}_{timeframe}.csv"
        data.to_csv(output_file, index=False)

        # Report
        date_range = f"{data['time'].min()} to {data['time'].max()}"
        logger.info(f"  Saved {len(data)} bars: {date_range}")

        return True

    except Exception as e:
        logger.error(f"  Error downloading {symbol}: {e}")
        return False


def get_all_ftmo_symbols() -> list:
    """Get all unique symbols for FTMO categories (spot equivalents)"""
    all_symbols = []
    all_symbols.extend(COMMODITIES_SPOT)
    all_symbols.extend(INDICES_SPOT)
    all_symbols.extend(CRYPTO_SPOT)
    all_symbols.extend(SPOT_FX_TIER1)
    all_symbols.extend(SPOT_FX_TIER2)
    all_symbols.extend(SPOT_FX_TIER3)
    all_symbols.extend(SPOT_FX_TIER4)
    # Remove duplicates while preserving order
    seen = set()
    unique = []
    for s in all_symbols:
        if s not in seen:
            seen.add(s)
            unique.append(s)
    return unique


def main():
    parser = argparse.ArgumentParser(description='Download historical data via yfinance for backtesting')
    parser.add_argument('--symbol', help='Single symbol to download')
    parser.add_argument('--symbols', help='Comma-separated list of symbols')
    parser.add_argument('--ftmo', action='store_true', help='Download ALL FTMO symbols (forex, commodities, indices, crypto)')
    parser.add_argument('--category', choices=list(CATEGORY_SYMBOLS.keys()),
                        help='Download specific category: commodities, indices, crypto, spot_fx_tier1-4, majors, crosses')
    parser.add_argument('--majors', action='store_true', help='Download major forex pairs')
    parser.add_argument('--crosses', action='store_true', help='Download cross pairs')
    parser.add_argument('--all', action='store_true', help='Download majors + crosses')
    parser.add_argument('--timeframe', default='H1', help='Timeframe (H1, H4, D1)')
    parser.add_argument('--years', type=int, default=10, help='Years of history (default: 10)')
    parser.add_argument('--output', default='data/historical', help='Output directory')

    args = parser.parse_args()

    # Determine symbols
    symbols = []
    if args.symbol:
        symbols = [args.symbol.upper()]
    elif args.symbols:
        symbols = [s.strip().upper() for s in args.symbols.split(',')]
    elif args.ftmo:
        symbols = get_all_ftmo_symbols()
    elif args.category:
        symbols = CATEGORY_SYMBOLS.get(args.category, [])
    elif args.majors:
        symbols = MAJOR_PAIRS
    elif args.crosses:
        symbols = CROSS_PAIRS
    elif args.all:
        symbols = MAJOR_PAIRS + CROSS_PAIRS
    else:
        symbols = MAJOR_PAIRS

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Downloading {len(symbols)} symbols: {', '.join(symbols)}")
    logger.info(f"Timeframe: {args.timeframe}, History: {args.years} years")
    logger.info(f"Output: {output_dir}")
    logger.info("-" * 60)

    success = 0
    failed = 0

    for symbol in symbols:
        if download_symbol(symbol, args.timeframe, args.years, output_dir):
            success += 1
        else:
            failed += 1

    logger.info("-" * 60)
    logger.info(f"Complete: {success} succeeded, {failed} failed")

    if success > 0:
        logger.info(f"\nData saved to: {output_dir}")
        logger.info("Usage: client.get_price_data('EURUSD', 'H1', extend_with_historical=True)")

    return 0 if failed == 0 else 1


if __name__ == '__main__':
    exit(main())
