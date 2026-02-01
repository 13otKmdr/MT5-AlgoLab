"""
Signal Verification Batch Runner (CSV-based)
Runs signal verification on multiple strategies from different categories using historical CSV data

Usage:
    python execution/verify_signals_batch.py --categories crypto,commodities,spot_fx_tier1 --timeframe H1
    python execution/verify_signals_batch.py --all-categories
"""
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import traceback

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import numpy as np

# Import strategy components
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from StrategyFactory.strategies.dynamic_strategy import DynamicNNFXStrategy

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class CSVDataLoader:
    """Load historical price data from CSV files"""

    @staticmethod
    def load_data(symbol: str, timeframe: str, bars: int = 1000) -> Optional[pd.DataFrame]:
        """
        Load historical data from CSV file

        Args:
            symbol: Symbol name (e.g., BTCUSD, EURUSD)
            timeframe: Timeframe (H1, H4, D1)
            bars: Maximum number of bars to load

        Returns:
            DataFrame with OHLCV data or None
        """
        # Map symbol names to file names
        symbol_map = {
            'BTCF26.sim': 'BTCUSD',
            'XAUG26.sim': 'XAUUSD',
            'XAUJ26.sim': 'XAUUSD',
            'USOILH26.sim': 'USOIL',
            'US500H26.sim': 'US500',
            'US100H26.sim': 'US100',
            'US30H26.sim': 'US30'
        }

        base_symbol = symbol_map.get(symbol, symbol.replace('.sim', ''))
        filename = f"data/historical/{base_symbol}_{timeframe}.csv"
        filepath = Path(filename)

        if not filepath.exists():
            logger.warning(f"Data file not found: {filename}")
            return None

        try:
            df = pd.read_csv(filepath)

            # Standardize column names
            df.columns = [c.lower() for c in df.columns]

            # Parse time column
            if 'time' in df.columns:
                df['time'] = pd.to_datetime(df['time'])

            # Ensure required columns exist
            required_cols = ['open', 'high', 'low', 'close']
            if not all(col in df.columns for col in required_cols):
                logger.error(f"Missing required columns in {filename}")
                return None

            # Add volume column if missing
            if 'volume' not in df.columns and 'tick_volume' in df.columns:
                df['volume'] = df['tick_volume']
            elif 'volume' not in df.columns:
                df['volume'] = 0

            # Select and rename columns to match strategy expectations
            df = df[['time', 'open', 'high', 'low', 'close', 'volume']].copy()
            df.columns = ['time', 'open', 'high', 'low', 'close', 'volume']

            # Limit to requested bars
            if len(df) > bars:
                df = df.tail(bars).reset_index(drop=True)

            logger.info(f"Loaded {len(df)} bars from {filename}")
            return df

        except Exception as e:
            logger.error(f"Failed to load {filename}: {e}")
            return None


class SignalVerificationBatch:
    """Run signal verification on multiple strategies using CSV data"""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results = []

    def load_strategies(self, category: str, timeframe: str) -> Optional[List[Dict]]:
        """Load strategies from candidate file"""
        filename = f"StrategyFactory/candidates/discovery_candidates_{category}_{timeframe}.json"
        filepath = Path(filename)

        if not filepath.exists():
            logger.warning(f"Candidate file not found: {filename}")
            return None

        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
                strategies = data.get('strategies', [])
                logger.info(f"Loaded {len(strategies)} strategies from {filename}")
                return strategies
        except Exception as e:
            logger.error(f"Failed to load {filename}: {e}")
            return None

    def verify_strategy(self, strategy_config: Dict[str, Any], bars: int = 500) -> Optional[Dict]:
        """
        Generate and verify signals from a single strategy

        Args:
            strategy_config: Strategy configuration
            bars: Number of bars to test

        Returns:
            Verification result dictionary or None if failed
        """
        symbol = strategy_config['symbol']
        timeframe = strategy_config['timeframe']

        logger.info(f"\n{'='*60}")
        logger.info(f"Verifying: {symbol} {timeframe}")
        logger.info(f"Trigger: {strategy_config['trigger']['name']}")
        logger.info(f"Confirmation: {strategy_config['confirmation']['name']}")
        logger.info(f"Baseline: {strategy_config['baseline']['name']}")
        logger.info(f"{'='*60}")

        try:
            # Load price data from CSV
            logger.info(f"Loading {bars} bars of price data from CSV...")
            price_data = CSVDataLoader.load_data(symbol, timeframe, bars=bars)

            if price_data is None or len(price_data) == 0:
                logger.error(f"Failed to load price data for {symbol}")
                return {
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'trigger': strategy_config['trigger']['name'],
                    'confirmation': strategy_config['confirmation']['name'],
                    'baseline': strategy_config['baseline']['name'],
                    'exit': strategy_config.get('exit', {}).get('name') if strategy_config.get('exit') else None,
                    'status': 'no_data',
                    'signal_count': 0,
                    'entry_signals': 0,
                    'exit_signals': 0,
                    'error': 'No price data available'
                }

            logger.info(f"Loaded {len(price_data)} bars")

            # Initialize strategy
            strategy = DynamicNNFXStrategy(strategy_config)
            strategy.calculate_indicators(price_data)

            # Generate signals
            logger.info("Generating signals...")
            signals = strategy.get_all_signals(price_data)

            if not signals:
                logger.warning("No signals generated")
                return {
                    'symbol': symbol,
                    'timeframe': timeframe,
                    'trigger': strategy_config['trigger']['name'],
                    'confirmation': strategy_config['confirmation']['name'],
                    'baseline': strategy_config['baseline']['name'],
                    'exit': strategy_config.get('exit', {}).get('name') if strategy_config.get('exit') else None,
                    'status': 'no_signals',
                    'signal_count': 0,
                    'entry_signals': 0,
                    'exit_signals': 0,
                    'error': None
                }

            # Analyze signals
            entry_signals = [s for s in signals if s['type'] == 'entry']
            exit_signals = [s for s in signals if s['type'] == 'exit']

            logger.info(f"Generated {len(entry_signals)} entry signals, {len(exit_signals)} exit signals")

            # Detailed analysis
            long_entries = [s for s in entry_signals if s['direction'] == 'long']
            short_entries = [s for s in entry_signals if s['direction'] == 'short']

            # Exit reason analysis
            exit_reasons = {}
            for s in exit_signals:
                reason = s.get('reason', 'unknown')
                exit_reasons[reason] = exit_reasons.get(reason, 0) + 1

            # Bar timing analysis
            bar_timing = {}
            if entry_signals:
                entry_bars = [s['index'] for s in entry_signals]
                bar_timing = {
                    'min_bar': int(min(entry_bars)),
                    'max_bar': int(max(entry_bars)),
                    'avg_bar': float(sum(entry_bars) / len(entry_bars)),
                    'first_signal_time': str(price_data.iloc[min(entry_bars)]['time']),
                    'last_signal_time': str(price_data.iloc[max(entry_bars)]['time'])
                }

                logger.info(f"Entry bars: min={bar_timing['min_bar']}, max={bar_timing['max_bar']}, avg={bar_timing['avg_bar']:.1f}")
                logger.info(f"Long entries: {len(long_entries)}, Short entries: {len(short_entries)}")
                logger.info(f"Exit reasons: {exit_reasons}")

            result = {
                'symbol': symbol,
                'timeframe': timeframe,
                'trigger': strategy_config['trigger']['name'],
                'trigger_params': strategy_config['trigger'].get('params', {}),
                'confirmation': strategy_config['confirmation']['name'],
                'confirmation_params': strategy_config['confirmation'].get('params', {}),
                'baseline': strategy_config['baseline']['name'],
                'baseline_params': strategy_config['baseline'].get('params', {}),
                'exit': strategy_config.get('exit', {}).get('name') if strategy_config.get('exit') else None,
                'status': 'success',
                'signal_count': len(signals),
                'entry_signals': len(entry_signals),
                'exit_signals': len(exit_signals),
                'long_entries': len(long_entries),
                'short_entries': len(short_entries),
                'exit_reasons': exit_reasons,
                'bar_timing': bar_timing,
                'data_range': {
                    'start': str(price_data.iloc[0]['time']),
                    'end': str(price_data.iloc[-1]['time']),
                    'total_bars': len(price_data)
                },
                'error': None
            }

            return result

        except Exception as e:
            logger.error(f"Error verifying {symbol}: {e}")
            logger.error(traceback.format_exc())
            return {
                'symbol': symbol,
                'timeframe': timeframe,
                'trigger': strategy_config['trigger']['name'],
                'confirmation': strategy_config['confirmation']['name'],
                'baseline': strategy_config['baseline']['name'],
                'exit': strategy_config.get('exit', {}).get('name') if strategy_config.get('exit') else None,
                'status': 'error',
                'signal_count': 0,
                'entry_signals': 0,
                'exit_signals': 0,
                'error': str(e)
            }

    def run_verification(self, categories: List[str], timeframe: str, max_per_category: int = 3, bars: int = 500) -> Dict:
        """
        Run verification on strategies from multiple categories

        Args:
            categories: List of category names
            timeframe: Timeframe to test
            max_per_category: Maximum strategies to test per category
            bars: Number of bars to test per strategy

        Returns:
            Verification report dictionary
        """
        logger.info(f"\n{'#'*60}")
        logger.info(f"# SIGNAL VERIFICATION BATCH")
        logger.info(f"# Categories: {', '.join(categories)}")
        logger.info(f"# Timeframe: {timeframe}")
        logger.info(f"# Max per category: {max_per_category}")
        logger.info(f"# Bars per strategy: {bars}")
        logger.info(f"{'#'*60}\n")

        start_time = datetime.now()

        for category in categories:
            logger.info(f"\n{'='*60}")
            logger.info(f"CATEGORY: {category}")
            logger.info(f"{'='*60}")

            strategies = self.load_strategies(category, timeframe)
            if not strategies:
                logger.warning(f"No strategies found for {category} {timeframe}")
                continue

            # Test up to max_per_category strategies
            for i, strategy in enumerate(strategies[:max_per_category]):
                logger.info(f"\n--- Strategy {i+1}/{min(len(strategies), max_per_category)} ---")
                result = self.verify_strategy(strategy, bars=bars)
                if result:
                    result['category'] = category
                    result['strategy_index'] = i
                    self.results.append(result)

        # Generate summary
        total = len(self.results)
        successful = sum(1 for r in self.results if r['status'] == 'success')
        no_signals = sum(1 for r in self.results if r['status'] == 'no_signals')
        no_data = sum(1 for r in self.results if r['status'] == 'no_data')
        errors = sum(1 for r in self.results if r['status'] == 'error')

        total_entry_signals = sum(r.get('entry_signals', 0) for r in self.results)
        total_exit_signals = sum(r.get('exit_signals', 0) for r in self.results)

        # Calculate success rate (only count successful + no_signals as valid)
        valid_results = successful + no_signals
        success_rate = valid_results / total if total > 0 else 0

        # Category breakdown
        category_stats = {}
        for r in self.results:
            cat = r['category']
            if cat not in category_stats:
                category_stats[cat] = {'total': 0, 'success': 0, 'signals': 0}
            category_stats[cat]['total'] += 1
            if r['status'] == 'success':
                category_stats[cat]['success'] += 1
                category_stats[cat]['signals'] += r.get('entry_signals', 0)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        summary = {
            'generated_at': datetime.now().isoformat(),
            'categories_tested': categories,
            'timeframe': timeframe,
            'bars_per_strategy': bars,
            'duration_seconds': duration,
            'total_strategies': total,
            'successful': successful,
            'no_signals': no_signals,
            'no_data': no_data,
            'errors': errors,
            'total_entry_signals': total_entry_signals,
            'total_exit_signals': total_exit_signals,
            'success_rate': success_rate,
            'category_breakdown': category_stats,
            'results': self.results
        }

        logger.info(f"\n{'='*60}")
        logger.info("VERIFICATION SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"Total strategies tested: {total}")
        logger.info(f"Successful: {successful}")
        logger.info(f"No signals: {no_signals}")
        logger.info(f"No data: {no_data}")
        logger.info(f"Errors: {errors}")
        logger.info(f"Total entry signals: {total_entry_signals}")
        logger.info(f"Total exit signals: {total_exit_signals}")
        logger.info(f"Success rate: {success_rate*100:.1f}%")
        logger.info(f"Duration: {duration:.1f} seconds")
        logger.info(f"\nCategory Breakdown:")
        for cat, stats in category_stats.items():
            logger.info(f"  {cat}: {stats['success']}/{stats['total']} successful, {stats['signals']} signals")
        logger.info(f"{'='*60}\n")

        return summary

    def save_report(self, report: Dict, filename: str = "signal_verification_report.json"):
        """Save verification report to JSON file"""
        filepath = self.output_dir / filename
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        logger.info(f"Report saved to: {filepath}")
        return filepath


def main():
    parser = argparse.ArgumentParser(description="Run signal verification on multiple strategies")
    parser.add_argument('--categories', type=str, default='crypto,commodities,spot_fx_tier1',
                        help='Comma-separated list of categories (default: crypto,commodities,spot_fx_tier1)')
    parser.add_argument('--timeframe', type=str, default='H1',
                        help='Timeframe to test (default: H1)')
    parser.add_argument('--max-per-category', type=int, default=3,
                        help='Maximum strategies to test per category (default: 3)')
    parser.add_argument('--bars', type=int, default=500,
                        help='Number of bars to test per strategy (default: 500)')
    parser.add_argument('--output', type=str, default='output',
                        help='Output directory (default: output)')
    parser.add_argument('--all-categories', action='store_true',
                        help='Test all available categories')

    args = parser.parse_args()

    # Determine categories to test
    if args.all_categories:
        categories = ['crypto', 'commodities', 'indices', 'spot_fx_tier1', 'spot_fx_tier2']
    else:
        categories = [c.strip() for c in args.categories.split(',')]

    # Run verification
    batch = SignalVerificationBatch(output_dir=args.output)

    try:
        report = batch.run_verification(
            categories=categories,
            timeframe=args.timeframe,
            max_per_category=args.max_per_category,
            bars=args.bars
        )

        # Save report
        report_path = batch.save_report(report)

        # Print summary
        print(f"\n{'='*60}")
        print("VERIFICATION COMPLETE")
        print(f"{'='*60}")
        print(f"Report: {report_path}")
        print(f"Strategies tested: {report['total_strategies']}")
        print(f"Success rate: {report['success_rate']*100:.1f}%")
        print(f"Total signals: {report['total_entry_signals']} entries, {report['total_exit_signals']} exits")

        # Check if verification passed (>95% strategies processed without errors)
        if report['success_rate'] >= 0.95:
            print(f"\n✓ VERIFICATION PASSED: Success rate {report['success_rate']*100:.1f}% ≥ 95%")
            return 0
        else:
            print(f"\n✗ VERIFICATION WARNING: Success rate {report['success_rate']*100:.1f}% < 95%")
            print(f"  This may be due to missing historical data or other issues.")
            return 1

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        logger.error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
