#!/usr/bin/env python3
"""
Resample M1 CSV data to higher timeframes (H1, H4, D1)

Usage:
    python execution/resample_m1_to_higher.py --input data/raw/EURUSD_M1.csv --timeframe H1
    python execution/resample_m1_to_higher.py --input data/raw/ --timeframe H4  # Process all M1 files
"""

import argparse
import pandas as pd
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

TIMEFRAME_RULES = {
    'M5': '5T',
    'M15': '15T',
    'M30': '30T',
    'H1': '1H',
    'H4': '4H',
    'D1': '1D',
    'W1': '1W',
}


def detect_and_parse_csv(path: Path) -> pd.DataFrame:
    """Auto-detect CSV format and parse to standard OHLCV DataFrame"""

    # Read sample to detect format
    sample = pd.read_csv(path, nrows=5)
    cols = sample.columns.tolist()
    cols_lower = [c.lower() for c in cols]

    # Detect time column
    time_col = None
    for candidate in ['time', 'datetime', 'date', 'timestamp', 'gmt time']:
        if candidate in cols_lower:
            time_col = cols[cols_lower.index(candidate)]
            break

    # HistData format: has separate Date and Time columns
    if 'date' in cols_lower and 'time' in cols_lower:
        df = pd.read_csv(path)
        date_col = cols[cols_lower.index('date')]
        time_c = cols[cols_lower.index('time')]
        df['datetime'] = pd.to_datetime(df[date_col].astype(str) + ' ' + df[time_c].astype(str))
        time_col = 'datetime'
    else:
        df = pd.read_csv(path)
        if time_col is None:
            # Assume first column is time
            time_col = cols[0]
        df[time_col] = pd.to_datetime(df[time_col], infer_datetime_format=True)

    # Rename to standard columns
    col_map = {time_col: 'time'}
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
        elif col_l in ['volume', 'vol', 'tick_volume', 'v']:
            col_map[col] = 'volume'

    df = df.rename(columns=col_map)

    # Ensure required columns
    required = ['time', 'open', 'high', 'low', 'close']
    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")

    if 'volume' not in df.columns:
        df['volume'] = 0

    # Sort and dedupe
    df = df.sort_values('time').drop_duplicates(subset=['time'], keep='last')
    df = df.set_index('time')

    return df[['open', 'high', 'low', 'close', 'volume']]


def resample_ohlcv(df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Resample OHLCV data to higher timeframe"""

    rule = TIMEFRAME_RULES.get(timeframe.upper())
    if rule is None:
        raise ValueError(f"Unknown timeframe: {timeframe}. Supported: {list(TIMEFRAME_RULES.keys())}")

    resampled = df.resample(rule).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()

    return resampled


def process_file(input_path: Path, timeframe: str, output_dir: Path):
    """Process a single M1 file"""

    logger.info(f"Processing {input_path.name}...")

    # Parse input
    df = detect_and_parse_csv(input_path)
    logger.info(f"  Loaded {len(df)} M1 bars ({df.index.min()} to {df.index.max()})")

    # Resample
    resampled = resample_ohlcv(df, timeframe)
    logger.info(f"  Resampled to {len(resampled)} {timeframe} bars")

    # Determine output filename
    # Extract symbol from filename (e.g., EURUSD_M1.csv -> EURUSD)
    stem = input_path.stem.upper()
    symbol = stem.replace('_M1', '').replace('M1', '').replace('_1MIN', '').rstrip('_')

    output_path = output_dir / f"{symbol}_{timeframe}.csv"

    # Save with MT5-compatible format
    output_df = resampled.reset_index()
    output_df.columns = ['time', 'open', 'high', 'low', 'close', 'tick_volume']
    output_df['spread'] = 0
    output_df['real_volume'] = 0

    output_df.to_csv(output_path, index=False)
    logger.info(f"  Saved to {output_path}")

    return output_path


def main():
    parser = argparse.ArgumentParser(description='Resample M1 data to higher timeframes')
    parser.add_argument('--input', required=True, help='Input M1 CSV file or directory')
    parser.add_argument('--timeframe', required=True, help='Target timeframe (H1, H4, D1, etc.)')
    parser.add_argument('--output-dir', default='data/historical', help='Output directory')

    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if input_path.is_file():
        process_file(input_path, args.timeframe, output_dir)
    elif input_path.is_dir():
        # Process all CSV files that look like M1 data
        m1_files = list(input_path.glob('*[Mm]1*.csv')) + list(input_path.glob('*1[Mm]in*.csv'))
        if not m1_files:
            m1_files = list(input_path.glob('*.csv'))  # Try all CSVs

        logger.info(f"Found {len(m1_files)} files to process")

        for csv_file in m1_files:
            try:
                process_file(csv_file, args.timeframe, output_dir)
            except Exception as e:
                logger.error(f"  Error processing {csv_file.name}: {e}")
    else:
        logger.error(f"Input path not found: {input_path}")
        return 1

    logger.info(f"\nDone! Files saved to {output_dir}")
    return 0


if __name__ == '__main__':
    exit(main())
