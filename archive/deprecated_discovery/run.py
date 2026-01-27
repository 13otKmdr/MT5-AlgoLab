#!/usr/bin/env python3
"""
Quick run script for Discovery Engine
Provides easy-to-use command-line interface
"""

import argparse
import sys
from pathlib import Path

# Add project root to path to allow importing 'execution' module
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from main import DiscoveryEngine


def main():
    parser = argparse.ArgumentParser(
        description="Discovery Engine - MT5 Strategy Discovery System"
    )

    parser.add_argument(
        "--config",
        default="config/strategies.json",
        help="Path to strategies configuration file (default: config/strategies.json)"
    )

    parser.add_argument(
        "--db",
        default="database/results.sqlite",
        help="Path to results database (default: database/results.sqlite)"
    )

    parser.add_argument(
        "--name",
        default="Discovery Run",
        help="Name for this discovery run (default: 'Discovery Run')"
    )

    parser.add_argument(
        "--symbol",
        default="EURUSD",
        help="Trading symbol (default: EURUSD)"
    )

    parser.add_argument(
        "--timeframe",
        default="H1",
        help="Chart timeframe (default: H1)"
    )

    parser.add_argument(
        "--max-tests",
        type=int,
        default=None,
        help="Maximum number of strategies to test (default: all)"
    )

    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top strategies to display (default: 5)"
    )

    parser.add_argument(
        "--list-only",
        action="store_true",
        help="Only list top strategies from database, don't run tests"
    )

    args = parser.parse_args()

    print("=" * 70)
    print("Discovery Engine - Python + MT5".center(70))
    print("=" * 70)
    print()

    # Initialize engine
    engine = DiscoveryEngine(
        config_path=args.config,
        db_path=args.db
    )

    if args.list_only:
        # Just list top strategies
        print(f"Top {args.top} Strategies from Database:")
        print("-" * 70)

        strategies = engine.get_top_strategies(limit=args.top)

        if not strategies:
            print("No strategies found in database.")
            print("Run a discovery session first.")
            return

        for i, strategy in enumerate(strategies, 1):
            print(f"\n{i}. {strategy['strategy_name']}")
            print(f"   Win Rate: {strategy['win_rate']}%")
            print(f"   Edge Score: {strategy['edge_score']}")
            print(f"   Profit Factor: {strategy['profit_factor']}")
            print(f"   Expectancy: {strategy['expectancy']}")
            print(f"   Total Trades: {strategy['total_trades']}")
            print(f"   Symbol/TF: {strategy['symbol']}/{strategy['timeframe']}")

    else:
        # Run discovery
        print(f"Configuration: {args.config}")
        print(f"Database: {args.db}")
        print(f"Symbol: {args.symbol}")
        print(f"Timeframe: {args.timeframe}")
        if args.max_tests:
            print(f"Max Tests: {args.max_tests}")
        print()

        try:
            engine.run_discovery(
                run_name=args.name,
                symbol=args.symbol,
                timeframe=args.timeframe,
                max_tests=args.max_tests
            )

            print()
            print("=" * 70)
            print(f"Top {args.top} Strategies:")
            print("=" * 70)

            # Display top strategies
            strategies = engine.get_top_strategies(limit=args.top)
            for i, strategy in enumerate(strategies, 1):
                print(f"\n{i}. {strategy['strategy_name']}")
                print(f"   Win Rate: {strategy['win_rate']}%")
                print(f"   Edge Score: {strategy['edge_score']}")
                print(f"   Profit Factor: {strategy['profit_factor']}")
                print(f"   Total Trades: {strategy['total_trades']}")

            print()
            print("=" * 70)
            print("Discovery Complete!")
            print("=" * 70)

        except KeyboardInterrupt:
            print("\n\nDiscovery interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n\nError during discovery: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)


if __name__ == "__main__":
    main()
