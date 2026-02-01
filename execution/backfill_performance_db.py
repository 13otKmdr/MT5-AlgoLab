"""
Backfill Historical Backtest Data into Performance Database
Reads existing backtest result JSON files and stores them in the performance database.

Usage:
    # Backfill all backtest results
    python execution/backfill_performance_db.py

    # Backfill specific category/timeframe
    python execution/backfill_performance_db.py --category spot_fx_tier1 --timeframe H4

    # Backfill from specific file
    python execution/backfill_performance_db.py --file StrategyFactory/reports/backtest_results_spot_fx_tier1_H4.json

    # Dry run (show what would be inserted without inserting)
    python execution/backfill_performance_db.py --dry-run
"""
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("BackfillPerformanceDB")

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from DiscoveryEngine.database.performance_db import StrategyPerformanceDB


def generate_strategy_id(strategy_def: Dict) -> int:
    """
    Generate a unique strategy ID from strategy definition components.

    Uses a hash of the strategy components to create a consistent ID.

    Args:
        strategy_def: Dictionary with trigger, confirmation, baseline, volume, exit

    Returns:
        Integer strategy ID
    """
    # Extract key components
    components = [
        strategy_def.get('trigger', ''),
        strategy_def.get('confirmation', ''),
        strategy_def.get('baseline', ''),
        strategy_def.get('volume', ''),
        strategy_def.get('exit', ''),
        str(strategy_def.get('exit_params', {}))
    ]

    # Create hash string
    hash_str = '|'.join(str(c) for c in components)

    # Generate numeric ID from hash
    hash_obj = hashlib.md5(hash_str.encode())
    return int(hash_obj.hexdigest()[:8], 16)


def load_backtest_file(filepath: Path) -> Optional[Dict]:
    """
    Load backtest results JSON file.

    Args:
        filepath: Path to backtest results JSON

    Returns:
        Parsed JSON dictionary or None if error
    """
    if not filepath.exists():
        logger.error(f"File not found: {filepath}")
        return None

    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        logger.info(f"Loaded backtest file: {filepath.name}")
        return data
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {filepath}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error loading {filepath}: {e}")
        return None


def extract_backtest_date(file_path: Path, metadata: Dict) -> str:
    """
    Extract backtest date from file path or metadata.

    Args:
        file_path: Path to the backtest file
        metadata: Metadata from the backtest JSON

    Returns:
        Date string in ISO format
    """
    # Try to get date from metadata
    if 'generated' in metadata:
        try:
            # Parse ISO format timestamp
            dt = datetime.fromisoformat(metadata['generated'])
            return dt.date().isoformat()
        except (ValueError, TypeError):
            pass

    # Try to extract date from filename
    # Format: backtest_results_YYYYMMDD_HHMMSS.json or backtest_results_category_timeframe.json
    filename = file_path.stem  # Remove .json

    # Try timestamp pattern
    if '_' in filename:
        parts = filename.split('_')
        # Check if second part looks like timestamp
        if len(parts) >= 2 and parts[1].isdigit() and len(parts[1]) >= 8:
            timestamp_str = parts[1]
            try:
                if len(timestamp_str) >= 8:
                    # YYYYMMDD format
                    year = timestamp_str[0:4]
                    month = timestamp_str[4:6]
                    day = timestamp_str[6:8]
                    return f"{year}-{month}-{day}"
            except (ValueError, IndexError):
                pass

    # Default to file modification time
    try:
        mod_time = datetime.fromtimestamp(file_path.stat().st_mtime)
        return mod_time.date().isoformat()
    except Exception:
        # Final fallback
        return datetime.now().date().isoformat()


def map_backtest_result(result: Dict, file_metadata: Dict, backtest_date: str) -> Dict:
    """
    Map backtest result JSON to database schema format.

    Args:
        result: Individual backtest result from JSON
        file_metadata: Metadata from the backtest file (config, etc.)
        backtest_date: Date of the backtest

    Returns:
        Dictionary matching record_backtest() schema
    """
    # Generate strategy ID and name
    strategy_def = {
        'trigger': result.get('trigger'),
        'confirmation': result.get('confirmation'),
        'baseline': result.get('baseline'),
        'volume': result.get('volume'),
        'exit': result.get('exit'),
        'exit_params': result.get('exit_params', {})
    }

    strategy_id = generate_strategy_id(strategy_def)

    # Create strategy name
    strategy_name_parts = [
        str(result.get('trigger', ''))[:10],
        str(result.get('confirmation', ''))[:10],
        str(result.get('baseline', ''))[:10],
        str(result.get('volume', ''))[:10],
        str(result.get('exit', ''))[:10]
    ]
    strategy_name = "-".join(filter(None, strategy_name_parts))

    # Extract validation flags
    is_isomorphic = result.get('is_isomorphic', True)  # Default True if not specified
    is_os_verified = result.get('os_verified', result.get('os_win_rate', 0) > 0)

    # Monte Carlo validation: risk_of_ruin = 0 means passed
    mc_risk_of_ruin = result.get('mc_risk_of_ruin', 1.0)
    monte_carlo_pass = mc_risk_of_ruin == 0.0

    # Build backtest config for storage
    backtest_config = {
        'is_ratio': file_metadata.get('config', {}).get('is_ratio'),
        'mc_iterations': file_metadata.get('config', {}).get('mc_iterations'),
        'exit_params': result.get('exit_params', {}),
        'news_filter': result.get('news_filter', False),
        'source_file': file_metadata.get('source', '')
    }

    # Map metrics
    total_trades = result.get('trades', 0)
    win_rate = result.get('win_rate', 0.0) * 100 if result.get('win_rate') else 0.0

    # Calculate winning/losing trades from win_rate and total_trades
    winning_trades = None
    losing_trades = None
    if total_trades > 0 and win_rate > 0:
        winning_trades = int(total_trades * (win_rate / 100))
        losing_trades = total_trades - winning_trades

    return {
        'strategy_id': strategy_id,
        'strategy_name': strategy_name,
        'symbol': result.get('symbol', ''),
        'timeframe': result.get('timeframe', ''),
        'backtest_date': backtest_date,
        'backtest_config': backtest_config,
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': win_rate,
        'average_win': None,  # Not in current format
        'average_loss': None,  # Not in current format
        'profit_factor': result.get('profit_factor'),
        'expectancy': None,  # Not in current format
        'edge_score': None,  # Not in current format
        'sharpe_ratio': result.get('sharpe_ratio'),
        'max_drawdown': None,  # Not in current format
        'max_drawdown_pct': result.get('max_drawdown_pct', result.get('drawdown')),
        'max_consecutive_wins': None,  # Not in current format
        'max_consecutive_losses': None,  # Not in current format
        'total_pnl': result.get('total_pips'),
        'is_isomorphic': is_isomorphic,
        'is_os_verified': is_os_verified,
        'monte_carlo_pass': monte_carlo_pass
    }


def backfill_file(filepath: Path, db: StrategyPerformanceDB, dry_run: bool = False) -> int:
    """
    Backfill a single backtest results file.

    Args:
        filepath: Path to backtest results JSON
        db: Performance database instance
        dry_run: If True, don't actually insert data

    Returns:
        Number of backtest results processed
    """
    data = load_backtest_file(filepath)
    if not data:
        return 0

    # Extract results array
    results = data.get('results', [])
    if not results:
        logger.warning(f"No results found in {filepath.name}")
        return 0

    # Extract backtest date
    backtest_date = extract_backtest_date(filepath, data)

    # Process each result
    processed = 0
    for result in results:
        try:
            backtest_record = map_backtest_result(result, data, backtest_date)

            if dry_run:
                logger.info(f"[DRY RUN] Would insert: {backtest_record['strategy_name']} "
                          f"on {backtest_record['symbol']} {backtest_record['timeframe']}")
            else:
                backtest_id = db.record_backtest(backtest_record)
                if backtest_id:
                    processed += 1
                else:
                    logger.warning(f"Failed to record backtest for {backtest_record['strategy_name']}")

        except Exception as e:
            logger.error(f"Error processing result: {e}")
            continue

    if not dry_run:
        logger.info(f"Backfilled {processed} results from {filepath.name}")
    else:
        logger.info(f"[DRY RUN] Would backfill {len(results)} results from {filepath.name}")

    return processed


def backfill_directory(directory: Path, db: StrategyPerformanceDB,
                       pattern: str = "backtest_results_*.json",
                       dry_run: bool = False) -> int:
    """
    Backfill all backtest results files in a directory.

    Args:
        directory: Directory containing backtest result JSONs
        db: Performance database instance
        pattern: Glob pattern for matching files
        dry_run: If True, don't actually insert data

    Returns:
        Total number of backtest results processed
    """
    if not directory.exists():
        logger.error(f"Directory not found: {directory}")
        return 0

    files = list(directory.glob(pattern))
    if not files:
        logger.warning(f"No files matching pattern '{pattern}' in {directory}")
        return 0

    logger.info(f"Found {len(files)} backtest result files to process")

    total_processed = 0
    for filepath in sorted(files):
        try:
            count = backfill_file(filepath, db, dry_run)
            total_processed += count
        except Exception as e:
            logger.error(f"Error processing {filepath.name}: {e}")
            continue

    return total_processed


def main():
    parser = argparse.ArgumentParser(
        description="Backfill historical backtest data into performance database"
    )
    parser.add_argument(
        '--file',
        type=str,
        help='Specific backtest results JSON file to backfill'
    )
    parser.add_argument(
        '--category',
        type=str,
        help='Asset category (e.g., spot_fx_tier1, crypto, commodities)'
    )
    parser.add_argument(
        '--timeframe',
        type=str,
        help='Timeframe filter (H1, H4, D1)'
    )
    parser.add_argument(
        '--reports-dir',
        type=str,
        default='StrategyFactory/reports',
        help='Directory containing backtest result JSON files'
    )
    parser.add_argument(
        '--db-path',
        type=str,
        default='database/performance.sqlite',
        help='Path to performance database'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be inserted without actually inserting'
    )

    args = parser.parse_args()

    # Determine what to backfill
    if args.file:
        # Single file mode
        filepath = Path(args.file)
        if not filepath.is_absolute():
            filepath = PROJECT_ROOT / filepath

        files_to_process = [filepath]
        mode = "single file"
    elif args.category:
        # Category/timeframe mode
        reports_dir = Path(args.reports_dir)
        if not reports_dir.is_absolute():
            reports_dir = PROJECT_ROOT / reports_dir

        if args.timeframe:
            pattern = f"backtest_results_{args.category}_{args.timeframe}.json"
        else:
            pattern = f"backtest_results_{args.category}_*.json"

        files_to_process = list(reports_dir.glob(pattern))
        mode = f"category '{args.category}'" + (f" timeframe '{args.timeframe}'" if args.timeframe else "")
    else:
        # All files mode
        reports_dir = Path(args.reports_dir)
        if not reports_dir.is_absolute():
            reports_dir = PROJECT_ROOT / reports_dir

        files_to_process = list(reports_dir.glob("backtest_results_*.json"))
        mode = "all backtest results"

    if not files_to_process:
        logger.error(f"No backtest result files found for {mode}")
        return 1

    logger.info(f"Backfill mode: {mode}")
    logger.info(f"Found {len(files_to_process)} files to process")

    if args.dry_run:
        logger.info("DRY RUN MODE - No data will be inserted")

    # Connect to database
    try:
        db_path = args.db_path
        if not Path(db_path).is_absolute():
            db_path = PROJECT_ROOT / db_path

        logger.info(f"Using database: {db_path}")

        with StrategyPerformanceDB(str(db_path)) as db:
            # Process files
            total_processed = 0
            for filepath in sorted(files_to_process):
                try:
                    count = backfill_file(filepath, db, args.dry_run)
                    total_processed += count
                except Exception as e:
                    logger.error(f"Error processing {filepath.name}: {e}")
                    continue

            # Summary
            if args.dry_run:
                logger.info(f"\n[DRY RUN SUMMARY] Would process {total_processed} backtest results")
            else:
                logger.info(f"\nBackfill complete: {total_processed} results inserted into database")

    except Exception as e:
        logger.error(f"Database error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
