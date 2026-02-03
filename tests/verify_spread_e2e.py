"""
End-to-End Verification: Spread Widening Simulation

This script performs comprehensive verification of all spread features:
1. Load spread_config.json with multipliers
2. Run backtest on EURUSD H1 data spanning multiple sessions
3. Verify session-based spread widening applied
4. Verify news-based spread widening applied (if news data available)
5. Check metrics include spread cost breakdown
6. Verify total_spread_cost > 0 in results
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent.parent / "execution"))

from StrategyFactory.backtesting.engine import BacktestEngine
from StrategyFactory.backtesting.spread_calculator import SpreadCalculator
from StrategyFactory.strategies.trix_aroon_ema import TrixAroonEmaStrategy


def create_test_data_eurusd_h1():
    """
    Create mock EURUSD H1 data spanning multiple trading sessions.

    Data spans:
    - Asian open: 00:00-02:00 GMT
    - Normal trading: 02:00-07:00 GMT
    - London open: 07:00-09:00 GMT
    - Normal trading: 09:00-12:00 GMT
    - NY open: 12:00-14:00 GMT
    - Normal trading: 14:00-20:00 GMT
    - Overnight: 20:00-00:00 GMT

    Returns:
        pd.DataFrame: OHLCV data with DatetimeIndex
    """
    np.random.seed(42)

    # Start from a Monday at 00:00 GMT
    start_date = datetime(2024, 1, 8, 0, 0, 0)  # Jan 8, 2024 is a Monday

    # Create 500 hours of data (~3 weeks)
    dates = pd.date_range(start=start_date, periods=500, freq='1H')

    # Generate realistic price data
    base_price = 1.0900
    price_changes = np.random.normal(0, 0.0005, 500)
    prices = [base_price]

    for change in price_changes[1:]:
        new_price = prices[-1] * (1 + change)
        prices.append(new_price)

    # Create OHLCV
    data = pd.DataFrame({
        'open': [p * (1 + np.random.uniform(-0.0002, 0)) for p in prices],
        'high': [p * (1 + np.random.uniform(0, 0.0004)) for p in prices],
        'low': [p * (1 + np.random.uniform(-0.0004, 0)) for p in prices],
        'close': prices,
        'volume': np.random.randint(1000, 10000, 500)
    }, index=dates)

    return data


def verify_session_spreads(spread_calculator, symbol='EURUSD'):
    """
    Verify session-based spread widening is working correctly.

    Args:
        spread_calculator: SpreadCalculator instance
        symbol: Symbol to test

    Returns:
        dict: Verification results
    """
    print("\n" + "="*80)
    print("VERIFICATION 1: Session-Based Spread Widening")
    print("="*80)

    results = {
        'passed': [],
        'failed': [],
        'session_spreads': {}
    }

    # Test different times during different sessions
    test_cases = [
        ('2024-01-08 01:00:00', 'asian_open', 1.5),       # During Asian open (00:00-02:00 GMT)
        ('2024-01-08 08:00:00', 'london_open', 2.0),      # During London open (07:00-09:00 GMT)
        ('2024-01-08 13:00:00', 'ny_open', 1.8),          # During NY open (12:00-14:00 GMT)
        ('2024-01-08 22:00:00', 'overnight', 1.3),        # During overnight (20:00-00:00 GMT)
        ('2024-01-08 15:00:00', None, 1.0),               # Normal trading hours (no multiplier)
    ]

    for timestamp_str, expected_session, expected_multiplier in test_cases:
        timestamp = pd.to_datetime(timestamp_str)

        # Get spread at this time
        spread = spread_calculator.get_spread(symbol, timestamp)

        # Detect session
        session = spread_calculator._detect_session(timestamp)

        # Calculate expected spread
        base_spread = 0.0001  # EURUSD base spread from config
        expected_spread = base_spread * expected_multiplier

        # Verify
        session_name = session if session else 'normal_hours'
        results['session_spreads'][session_name] = {
            'timestamp': timestamp_str,
            'spread': float(spread),
            'expected_spread': float(expected_spread),
            'multiplier': float(spread / base_spread) if spread > 0 else 0
        }

        print(f"\n{timestamp_str} ({session_name}):")
        print(f"  Spread: {spread:.6f}")
        print(f"  Expected: {expected_spread:.6f}")
        print(f"  Multiplier: {spread / base_spread:.2f}x")

        if abs(spread - expected_spread) < 0.000001:
            results['passed'].append(f"Session {session_name}: {spread:.6f} (expected {expected_spread:.6f})")
            print(f"  ✓ PASSED")
        else:
            results['failed'].append(f"Session {session_name}: {spread:.6f} != {expected_spread:.6f}")
            print(f"  ✗ FAILED")

    return results


def verify_news_spreads(spread_calculator, symbol='EURUSD'):
    """
    Verify news-based spread widening is working correctly.

    Args:
        spread_calculator: SpreadCalculator instance
        symbol: Symbol to test

    Returns:
        dict: Verification results
    """
    print("\n" + "="*80)
    print("VERIFICATION 2: News-Based Spread Widening")
    print("="*80)

    results = {
        'passed': [],
        'failed': [],
        'news_spreads': {}
    }

    # Check if news calendar is available
    has_news_calendar = spread_calculator.news_loader is not None

    if not has_news_calendar:
        print("\n⚠ News calendar not available - testing manual news flags")
        test_cases = [
            (None, 'high', 3.0),   # High impact news
            (None, 'medium', 2.0),  # Medium impact news
            (None, 'low', 1.0),     # Low impact (no multiplier)
        ]

        for timestamp_str, impact, expected_multiplier in test_cases:
            timestamp = pd.to_datetime('2024-01-08 14:30:00')

            # Get spread with manual news flag
            spread = spread_calculator.get_spread(
                symbol,
                timestamp,
                has_news=(impact != 'low'),
                news_impact=impact if impact != 'low' else None
            )

            # Calculate expected spread
            base_spread = 0.0001  # EURUSD base spread
            expected_spread = base_spread * expected_multiplier

            # Verify
            results['news_spreads'][f'news_{impact}'] = {
                'spread': float(spread),
                'expected_spread': float(expected_spread),
                'multiplier': float(spread / base_spread) if spread > 0 else 0
            }

            print(f"\n{impact.upper()} impact news:")
            print(f"  Spread: {spread:.6f}")
            print(f"  Expected: {expected_spread:.6f}")
            print(f"  Multiplier: {spread / base_spread:.2f}x")

            if abs(spread - expected_spread) < 0.000001:
                results['passed'].append(f"News {impact}: {spread:.6f} (expected {expected_spread:.6f})")
                print(f"  ✓ PASSED")
            else:
                results['failed'].append(f"News {impact}: {spread:.6f} != {expected_spread:.6f}")
                print(f"  ✗ FAILED")
    else:
        print("\n✓ News calendar available - automatic news detection enabled")
        results['passed'].append("News calendar loader initialized")

    return results


def run_backtest_with_spread():
    """
    Run a full backtest with spread features enabled.

    Returns:
        dict: Backtest results
    """
    print("\n" + "="*80)
    print("VERIFICATION 3: Full Backtest with Spread Features")
    print("="*80)

    # Load spread config
    with open('StrategyFactory/config/spread_config.json', 'r') as f:
        spread_config = json.load(f)

    print(f"\n✓ Loaded spread_config.json")
    print(f"  Base spread (EURUSD): {spread_config['symbols']['forex_majors']['EURUSD']['base_spread']:.6f}")
    print(f"  London open multiplier: {spread_config['multipliers']['session_transitions']['london_open']['multiplier']}x")
    print(f"  High-impact news multiplier: {spread_config['multipliers']['news_events']['high_impact']['multiplier']}x")

    # Create test data
    print("\n✓ Creating test EURUSD H1 data (500 hours)")
    data = create_test_data_eurusd_h1()
    print(f"  Date range: {data.index[0]} to {data.index[-1]}")
    print(f"  Price range: {data['low'].min():.5f} - {data['high'].max():.5f}")

    # Create strategy
    print("\n✓ Creating TRIX + Aroon + EMA strategy")
    strategy = TrixAroonEmaStrategy(
        trix_period=14,
        aroon_period=14,
        atr_period=14,
        ema_period=200,
        atr_multiplier=2.0,
        max_hold_candles=20
    )
    print(f"  Strategy: {strategy.get_strategy_info()['name']}")

    # Create backtest engine with spread
    print("\n✓ Initializing BacktestEngine with spread_config")
    engine = BacktestEngine(
        strategy=strategy,
        initial_balance=10000,
        lot_size=0.01,
        spread_config=spread_config,
        symbol='EURUSD'
    )
    print(f"  Spread calculator: {'✓ Initialized' if engine.spread_calculator else '✗ Not initialized'}")

    # Run backtest (skip first 200 bars for EMA calculation)
    print("\n✓ Running backtest (starting from bar 200 for EMA warmup)...")
    result = engine.run(data, start_index=200, end_index=len(data))

    # Print summary
    print(f"\n  Backtest completed:")
    print(f"    Total trades: {len(result['positions'])}")
    print(f"    Final balance: ${result['balance']:,.2f}")
    print(f"    Net P&L: ${result['balance'] - 10000:,.2f}")

    return result


def verify_spread_metrics(result):
    """
    Verify that metrics include spread cost breakdown.

    Args:
        result: Backtest results dictionary

    Returns:
        dict: Verification results
    """
    print("\n" + "="*80)
    print("VERIFICATION 4: Spread Cost Breakdown in Metrics")
    print("="*80)

    results = {
        'passed': [],
        'failed': []
    }

    metrics = result.get('metrics', {})

    # Check for spread cost metrics
    spread_metrics = [
        ('total_spread_cost', 'Total spread cost'),
        ('avg_spread_cost', 'Average spread cost per trade')
    ]

    print("\nSpread Cost Metrics:")
    for metric_key, metric_name in spread_metrics:
        if metric_key in metrics:
            value = metrics[metric_key]
            print(f"  ✓ {metric_name}: {value}")
            results['passed'].append(f"{metric_name}: {value}")
        else:
            print(f"  ✗ {metric_name}: NOT FOUND")
            results['failed'].append(f"{metric_name}: Missing from metrics")

    return results


def verify_total_spread_cost(result):
    """
    Verify that total_spread_cost > 0 in results.

    Args:
        result: Backtest results dictionary

    Returns:
        dict: Verification results
    """
    print("\n" + "="*80)
    print("VERIFICATION 5: Total Spread Cost > 0")
    print("="*80)

    results = {
        'passed': [],
        'failed': [],
        'spread_costs': {}
    }

    positions = result.get('positions', [])

    print(f"\nAnalyzing {len(positions)} positions for spread costs...")

    if not positions:
        print("  ⚠ No positions opened - unable to verify spread costs")
        results['failed'].append("No positions opened during backtest")
        return results

    total_spread_sum = 0
    positions_with_spread = 0

    for i, pos_dict in enumerate(positions):
        # Check if position has spread cost tracking
        if 'total_spread_cost' in pos_dict:
            spread_cost = pos_dict['total_spread_cost']
            entry_spread = pos_dict.get('entry_spread', 0)
            exit_spread = pos_dict.get('exit_spread', 0)

            total_spread_sum += spread_cost
            positions_with_spread += 1

            results['spread_costs'][f'position_{i+1}'] = {
                'entry_spread': float(entry_spread),
                'exit_spread': float(exit_spread),
                'total_spread_cost': float(spread_cost)
            }

            if i < 5:  # Show first 5 positions
                print(f"\n  Position {i+1}:")
                print(f"    Entry spread: {entry_spread:.6f}")
                print(f"    Exit spread: {exit_spread:.6f}")
                print(f"    Total spread cost: {spread_cost:.6f}")

    print(f"\nSummary:")
    print(f"  Positions with spread tracking: {positions_with_spread}/{len(positions)}")
    print(f"  Total spread cost across all positions: {total_spread_sum:.6f}")

    if total_spread_sum > 0:
        results['passed'].append(f"Total spread cost: {total_spread_sum:.6f} > 0")
        print(f"  ✓ PASSED: Total spread cost > 0")
    else:
        results['failed'].append(f"Total spread cost: {total_spread_sum:.6f} (expected > 0)")
        print(f"  ✗ FAILED: Total spread cost = 0")

    return results


def main():
    """Main verification workflow."""
    print("\n" + "="*80)
    print("END-TO-END VERIFICATION: Spread Widening Simulation")
    print("="*80)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Initialize spread calculator
    print("\nInitializing SpreadCalculator...")
    spread_calc = SpreadCalculator(config_path='StrategyFactory/config/spread_config.json')
    print("✓ SpreadCalculator initialized")

    # Verification 1: Session-based spreads
    session_results = verify_session_spreads(spread_calc)

    # Verification 2: News-based spreads
    news_results = verify_news_spreads(spread_calc)

    # Verification 3: Full backtest
    backtest_result = run_backtest_with_spread()

    # Verification 4: Spread metrics
    metrics_results = verify_spread_metrics(backtest_result)

    # Verification 5: Total spread cost
    total_cost_results = verify_total_spread_cost(backtest_result)

    # Print final summary
    print("\n" + "="*80)
    print("VERIFICATION SUMMARY")
    print("="*80)

    all_passed = []
    all_failed = []

    for result_dict in [session_results, news_results, metrics_results, total_cost_results]:
        all_passed.extend(result_dict.get('passed', []))
        all_failed.extend(result_dict.get('failed', []))

    print(f"\nTotal Checks: {len(all_passed) + len(all_failed)}")
    print(f"Passed: {len(all_passed)}")
    print(f"Failed: {len(all_failed)}")

    if all_passed:
        print("\n✓ Passed checks:")
        for check in all_passed:
            print(f"  ✓ {check}")

    if all_failed:
        print("\n✗ Failed checks:")
        for check in all_failed:
            print(f"  ✗ {check}")

    # Final result
    print("\n" + "="*80)
    if len(all_failed) == 0:
        print("✓✓✓ ALL VERIFICATIONS PASSED ✓✓✓")
        print("="*80)
        return 0
    else:
        print("✗✗✗ SOME VERIFICATIONS FAILED ✗✗✗")
        print("="*80)
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
