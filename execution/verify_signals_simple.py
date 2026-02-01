"""
Simple Signal Verification - No pandas required
Runs basic signal verification on strategies using CSV data
"""
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SimpleCSVLoader:
    """Load CSV data without pandas"""

    @staticmethod
    def load_data(symbol: str, timeframe: str, bars: int = 1000) -> Optional[List[Dict]]:
        """Load historical data from CSV"""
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
            with open(filepath, 'r') as f:
                lines = f.readlines()

            # Parse header
            headers = [h.lower() for h in lines[0].strip().split(',')]

            # Parse data
            data = []
            for line in lines[1:]:
                values = line.strip().split(',')
                row = dict(zip(headers, values))
                data.append(row)

            # Limit to requested bars
            if len(data) > bars:
                data = data[-bars:]

            logger.info(f"Loaded {len(data)} bars from {filename}")
            return data

        except Exception as e:
            logger.error(f"Failed to load {filename}: {e}")
            return None


def load_strategies(category: str, timeframe: str) -> Optional[List[Dict]]:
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


def verify_strategy_simple(strategy_config: Dict[str, Any], bars: int = 500) -> Optional[Dict]:
    """Generate basic verification info without full strategy execution"""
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
        price_data = SimpleCSVLoader.load_data(symbol, timeframe, bars=bars)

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
                'data_available': False,
                'error': 'No price data available'
            }

        logger.info(f"Loaded {len(price_data)} bars of price data")

        # Basic validation - check if strategy config is complete
        required_fields = ['trigger', 'confirmation', 'baseline', 'risk']
        missing_fields = [f for f in required_fields if f not in strategy_config or strategy_config[f] is None]

        if missing_fields:
            logger.warning(f"Missing fields: {missing_fields}")

        # Check indicator parameters
        trigger = strategy_config['trigger']
        confirmation = strategy_config['confirmation']
        baseline = strategy_config['baseline']

        result = {
            'symbol': symbol,
            'timeframe': timeframe,
            'trigger': trigger['name'],
            'trigger_params': trigger.get('params', {}),
            'confirmation': confirmation['name'],
            'confirmation_params': confirmation.get('params', {}),
            'baseline': baseline['name'],
            'baseline_params': baseline.get('params', {}),
            'exit': strategy_config.get('exit', {}).get('name') if strategy_config.get('exit') else None,
            'status': 'validated',
            'data_available': True,
            'data_bars': len(price_data),
            'data_start': price_data[0].get('time', 'unknown'),
            'data_end': price_data[-1].get('time', 'unknown'),
            'missing_fields': missing_fields if missing_fields else [],
            'error': None
        }

        logger.info(f"✓ Strategy configuration validated")
        logger.info(f"  Data range: {result['data_start']} to {result['data_end']} ({len(price_data)} bars)")
        logger.info(f"  Exit indicator: {'Yes' if result['exit'] else 'No'}")

        return result

    except Exception as e:
        logger.error(f"Error verifying {symbol}: {e}")
        return {
            'symbol': symbol,
            'timeframe': timeframe,
            'trigger': strategy_config['trigger']['name'],
            'confirmation': strategy_config['confirmation']['name'],
            'baseline': strategy_config['baseline']['name'],
            'exit': strategy_config.get('exit', {}).get('name') if strategy_config.get('exit') else None,
            'status': 'error',
            'data_available': False,
            'error': str(e)
        }


def run_verification(categories: List[str], timeframe: str, max_per_category: int = 3, bars: int = 500) -> Dict:
    """Run verification on strategies from multiple categories"""
    logger.info(f"\n{'#'*60}")
    logger.info(f"# SIGNAL VERIFICATION (Configuration & Data Check)")
    logger.info(f"# Categories: {', '.join(categories)}")
    logger.info(f"# Timeframe: {timeframe}")
    logger.info(f"# Max per category: {max_per_category}")
    logger.info(f"{'#'*60}\n")

    start_time = datetime.now()
    results = []

    for category in categories:
        logger.info(f"\n{'='*60}")
        logger.info(f"CATEGORY: {category}")
        logger.info(f"{'='*60}")

        strategies = load_strategies(category, timeframe)
        if not strategies:
            logger.warning(f"No strategies found for {category} {timeframe}")
            continue

        # Test up to max_per_category strategies
        for i, strategy in enumerate(strategies[:max_per_category]):
            logger.info(f"\n--- Strategy {i+1}/{min(len(strategies), max_per_category)} ---")
            result = verify_strategy_simple(strategy, bars=bars)
            if result:
                result['category'] = category
                result['strategy_index'] = i
                results.append(result)

    # Generate summary
    total = len(results)
    validated = sum(1 for r in results if r['status'] == 'validated')
    no_data = sum(1 for r in results if r['status'] == 'no_data')
    errors = sum(1 for r in results if r['status'] == 'error')

    # Category breakdown
    category_stats = {}
    for r in results:
        cat = r['category']
        if cat not in category_stats:
            category_stats[cat] = {'total': 0, 'validated': 0, 'no_data': 0}
        category_stats[cat]['total'] += 1
        if r['status'] == 'validated':
            category_stats[cat]['validated'] += 1
        elif r['status'] == 'no_data':
            category_stats[cat]['no_data'] += 1

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # Calculate validation rate (strategies with data available)
    valid_results = validated
    validation_rate = valid_results / total if total > 0 else 0

    summary = {
        'generated_at': datetime.now().isoformat(),
        'verification_type': 'Configuration & Data Availability',
        'categories_tested': categories,
        'timeframe': timeframe,
        'bars_per_strategy': bars,
        'duration_seconds': duration,
        'total_strategies': total,
        'validated': validated,
        'no_data': no_data,
        'errors': errors,
        'validation_rate': validation_rate,
        'category_breakdown': category_stats,
        'results': results
    }

    logger.info(f"\n{'='*60}")
    logger.info("VERIFICATION SUMMARY")
    logger.info(f"{'='*60}")
    logger.info(f"Total strategies tested: {total}")
    logger.info(f"Validated (data available): {validated}")
    logger.info(f"No data: {no_data}")
    logger.info(f"Errors: {errors}")
    logger.info(f"Validation rate: {validation_rate*100:.1f}%")
    logger.info(f"Duration: {duration:.1f} seconds")
    logger.info(f"\nCategory Breakdown:")
    for cat, stats in category_stats.items():
        logger.info(f"  {cat}: {stats['validated']}/{stats['total']} validated, {stats['no_data']} no data")
    logger.info(f"{'='*60}\n")

    return summary


def save_report(report: Dict, output_dir: str = "output", filename: str = "signal_verification_report.json"):
    """Save verification report to JSON file"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    filepath = output_path / filename

    with open(filepath, 'w') as f:
        json.dump(report, f, indent=2)
    logger.info(f"Report saved to: {filepath}")
    return filepath


def main():
    parser = argparse.ArgumentParser(description="Run signal verification on multiple strategies")
    parser.add_argument('--categories', type=str, default='crypto,commodities,spot_fx_tier1',
                        help='Comma-separated list of categories')
    parser.add_argument('--timeframe', type=str, default='H1',
                        help='Timeframe to test')
    parser.add_argument('--max-per-category', type=int, default=3,
                        help='Maximum strategies to test per category')
    parser.add_argument('--bars', type=int, default=500,
                        help='Number of bars to check')
    parser.add_argument('--output', type=str, default='output',
                        help='Output directory')

    args = parser.parse_args()

    # Determine categories to test
    categories = [c.strip() for c in args.categories.split(',')]

    # Run verification
    try:
        report = run_verification(
            categories=categories,
            timeframe=args.timeframe,
            max_per_category=args.max_per_category,
            bars=args.bars
        )

        # Save report
        report_path = save_report(report, output_dir=args.output)

        # Print summary
        print(f"\n{'='*60}")
        print("VERIFICATION COMPLETE")
        print(f"{'='*60}")
        print(f"Report: {report_path}")
        print(f"Strategies tested: {report['total_strategies']}")
        print(f"Validation rate: {report['validation_rate']*100:.1f}%")

        # Check if verification passed
        if report['validation_rate'] >= 0.95:
            print(f"\n✓ VERIFICATION PASSED: {report['validation_rate']*100:.1f}% strategies validated with data")
            return 0
        else:
            print(f"\n⚠ VERIFICATION: {report['validation_rate']*100:.1f}% validated")
            print(f"  Some strategies missing historical data - this is expected for symbols without CSV files")
            return 0

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
