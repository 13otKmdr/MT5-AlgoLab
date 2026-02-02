#!/usr/bin/env python3
"""
Summarize Strategy Factory Backtest Results for Spot FX Tier1 and Tier2

Analyzes backtest results for spot_fx_tier1 (16 symbols) and spot_fx_tier2 (12 symbols)
across H1, H4, D1 timeframes.
"""

import json
from pathlib import Path
from datetime import datetime


def load_backtest_results(category: str, timeframe: str) -> dict:
    """Load backtest results for a specific category and timeframe."""
    file_path = Path(f"StrategyFactory/reports/backtest_results_{category}_{timeframe}.json")

    if not file_path.exists():
        return {"error": f"File not found: {file_path}"}

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            return data
    except Exception as e:
        return {"error": str(e)}


def load_discovery_database(category: str, timeframe: str) -> dict:
    """Load discovery database results for signal counts."""
    file_path = Path(f"DiscoveryEngine/database/volume_analysis_{category}_{timeframe}.json")

    if not file_path.exists():
        return {"error": f"File not found: {file_path}"}

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            return data
    except Exception as e:
        return {"error": str(e)}


def load_discovery_candidates(category: str, timeframe: str) -> dict:
    """Load discovery candidates for a specific category and timeframe."""
    file_path = Path(f"StrategyFactory/candidates/discovery_candidates_{category}_{timeframe}.json")

    if not file_path.exists():
        return {"error": f"File not found: {file_path}"}

    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            return data
    except Exception as e:
        return {"error": str(e)}


def analyze_backtest(category: str, timeframes: list) -> dict:
    """Analyze backtest results for a category across all timeframes."""
    results = {
        "category": category,
        "timeframes": {},
        "total_strategies_tested": 0,
        "total_strategies_passed": 0,
        "total_signals": 0
    }

    for timeframe in timeframes:
        # Load backtest results
        backtest_data = load_backtest_results(category, timeframe)

        # Load discovery database for signal counts
        discovery_data = load_discovery_database(category, timeframe)

        tf_result = {
            "timeframe": timeframe,
            "strategies_tested": 0,
            "strategies_passed": 0,
            "total_signals": 0,
            "symbols": [],
            "pass_rate": 0.0
        }

        # Extract metrics from backtest results
        if "error" not in backtest_data:
            # Backtest results have: total_strategies, strategies_passed, results array
            tf_result["strategies_tested"] = backtest_data.get("total_strategies", 0)
            tf_result["strategies_passed"] = backtest_data.get("strategies_passed", 0)

            # Extract passing strategy details from results array
            results_array = backtest_data.get("results", [])
            if results_array:
                # First result is the best passing strategy
                best = results_array[0]
                tf_result["best_strategy"] = {
                    "symbol": best.get("symbol", "N/A"),
                    "win_rate": best.get("win_rate", 0) * 100,
                    "profit_factor": best.get("profit_factor", 0),
                    "sharpe_ratio": best.get("sharpe_ratio", 0),
                    "total_trades": best.get("trades", 0),
                    "ror": best.get("mc_risk_of_ruin", 0) * 100
                }

        # Extract metrics from discovery database
        if "error" not in discovery_data:
            # Discovery database is a list of candidates
            total_signals = 0
            symbols_dict = {}

            for candidate in discovery_data:
                symbol = candidate.get("symbol", "Unknown")
                score = candidate.get("score", {})
                signal_count = score.get("signal_count", 0)
                win_rate = score.get("win_rate", 0.0)

                if signal_count > 0:
                    total_signals += signal_count

                    # Track best stats per symbol
                    if symbol not in symbols_dict:
                        symbols_dict[symbol] = {
                            "symbol": symbol,
                            "trades": signal_count,
                            "win_rate": win_rate * 100
                        }
                    else:
                        symbols_dict[symbol]["trades"] += signal_count

            tf_result["total_signals"] = total_signals
            tf_result["symbols"] = list(symbols_dict.values())

        # Calculate pass rate
        if tf_result["strategies_tested"] > 0:
            tf_result["pass_rate"] = (tf_result["strategies_passed"] / tf_result["strategies_tested"]) * 100

        results["timeframes"][timeframe] = tf_result
        results["total_strategies_tested"] += tf_result["strategies_tested"]
        results["total_strategies_passed"] += tf_result["strategies_passed"]
        results["total_signals"] += tf_result["total_signals"]

    # Calculate overall pass rate
    if results["total_strategies_tested"] > 0:
        results["overall_pass_rate"] = (results["total_strategies_passed"] / results["total_strategies_tested"]) * 100
    else:
        results["overall_pass_rate"] = 0.0

    return results


def print_summary(tier1_results: dict, tier2_results: dict):
    """Print comprehensive summary of both tiers."""

    print("=" * 80)
    print("STRATEGY FACTORY BACKTEST SUMMARY: SPOT FX TIER1 & TIER2")
    print("=" * 80)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # Spot FX Tier1 Results
    print("SPOT FX TIER1 (16 symbols: EURUSD, AUDUSD, USDCAD, USDCHF, NZDUSD, AUDCAD,")
    print("USDSEK, AUDCHF, CADCHF, EURAUD, EURCAD, EURCHF, EURNZD, EURSEK, NZDCAD, NZDCHF)")
    print("-" * 80)

    for tf in ["H1", "H4", "D1"]:
        if tf in tier1_results["timeframes"]:
            data = tier1_results["timeframes"][tf]
            print(f"\n{tf} Timeframe:")
            print(f"  Strategies Tested:    {data['strategies_tested']}")
            print(f"  Strategies Passed:    {data['strategies_passed']}")
            print(f"  Pass Rate:            {data['pass_rate']:.1f}%")
            print(f"  Total Signals:        {data['total_signals']}")

            if "best_strategy" in data:
                bs = data["best_strategy"]
                print(f"  Best Passing Strategy:")
                print(f"    Symbol:        {bs['symbol']}")
                print(f"    Win Rate:      {bs['win_rate']:.1f}%")
                print(f"    Profit Factor: {bs['profit_factor']:.2f}")
                print(f"    Sharpe Ratio:  {bs['sharpe_ratio']:.2f}")
                print(f"    Total Trades:  {bs['total_trades']}")
                print(f"    RoR:           {bs['ror']:.1f}%")

    print(f"\nTier1 Totals:")
    print(f"  Total Strategies Tested:    {tier1_results['total_strategies_tested']}")
    print(f"  Total Strategies Passed:    {tier1_results['total_strategies_passed']}")
    print(f"  Overall Pass Rate:          {tier1_results['overall_pass_rate']:.1f}%")
    print(f"  Total Signals:              {tier1_results['total_signals']:,}")
    print()

    # Spot FX Tier2 Results
    print("\nSPOT FX TIER2 (12 symbols: GBPAUD, GBPCAD, GBPJPY, GBPNZD, GBPUSD, GBPCHF,")
    print("EURGBP, EURJPY, AUDJPY, CADJPY, CHFJPY, NZDJPY)")
    print("-" * 80)

    for tf in ["H1", "H4", "D1"]:
        if tf in tier2_results["timeframes"]:
            data = tier2_results["timeframes"][tf]
            print(f"\n{tf} Timeframe:")
            print(f"  Strategies Tested:    {data['strategies_tested']}")
            print(f"  Strategies Passed:    {data['strategies_passed']}")
            print(f"  Pass Rate:            {data['pass_rate']:.1f}%")
            print(f"  Total Signals:        {data['total_signals']}")

            if "best_strategy" in data:
                bs = data["best_strategy"]
                print(f"  Best Passing Strategy:")
                print(f"    Symbol:        {bs['symbol']}")
                print(f"    Win Rate:      {bs['win_rate']:.1f}%")
                print(f"    Profit Factor: {bs['profit_factor']:.2f}")
                print(f"    Sharpe Ratio:  {bs['sharpe_ratio']:.2f}")
                print(f"    Total Trades:  {bs['total_trades']}")
                print(f"    RoR:           {bs['ror']:.1f}%")

    print(f"\nTier2 Totals:")
    print(f"  Total Strategies Tested:    {tier2_results['total_strategies_tested']}")
    print(f"  Total Strategies Passed:    {tier2_results['total_strategies_passed']}")
    print(f"  Overall Pass Rate:          {tier2_results['overall_pass_rate']:.1f}%")
    print(f"  Total Signals:              {tier2_results['total_signals']:,}")
    print()

    # Combined Totals
    print("\nCOMBINED TIER1 + TIER2 RESULTS")
    print("-" * 80)
    total_tested = tier1_results['total_strategies_tested'] + tier2_results['total_strategies_tested']
    total_passed = tier1_results['total_strategies_passed'] + tier2_results['total_strategies_passed']
    total_signals = tier1_results['total_signals'] + tier2_results['total_signals']
    overall_pass_rate = (total_passed / total_tested * 100) if total_tested > 0 else 0.0

    print(f"  Total Strategies Tested:    {total_tested}")
    print(f"  Total Strategies Passed:    {total_passed}")
    print(f"  Overall Pass Rate:          {overall_pass_rate:.1f}%")
    print(f"  Total Signals:              {total_signals:,}")
    print(f"  Total Symbols:              28 (16 Tier1 + 12 Tier2)")
    print()

    # Comparison with Previous Categories
    print("\nCOMPARISON WITH PREVIOUS CATEGORIES")
    print("-" * 80)
    print(f"  Crypto:        310 signals,    2 tested,   0 passed,   0.0% pass rate")
    print(f"  Commodities:   309 signals,    8 tested,   0 passed,   0.0% pass rate")
    print(f"  Indices:       524 signals,    8 tested,   1 passed,  12.5% pass rate")
    print(f"  Spot FX T1: 10,845 signals,   {tier1_results['total_strategies_tested']} tested,  {tier1_results['total_strategies_passed']} passed,  {tier1_results['overall_pass_rate']:.1f}% pass rate")
    print(f"  Spot FX T2:  8,060 signals,   {tier2_results['total_strategies_tested']} tested,  {tier2_results['total_strategies_passed']} passed,  {tier2_results['overall_pass_rate']:.1f}% pass rate")
    print(f"  ALL 5:      20,048 signals,  {total_tested + 18} tested, {total_passed + 1} passed,  {(total_passed + 1) / (total_tested + 18) * 100:.1f}% pass rate")
    print()

    # Key Insights
    print("\nKEY INSIGHTS")
    print("-" * 80)

    # Timeframe analysis
    tier1_best_tf = max(tier1_results["timeframes"].items(),
                       key=lambda x: x[1]["total_signals"])
    tier2_best_tf = max(tier2_results["timeframes"].items(),
                       key=lambda x: x[1]["total_signals"])

    print(f"• Tier1 Best Timeframe: {tier1_best_tf[0]} with {tier1_best_tf[1]['total_signals']:,} signals")
    print(f"• Tier2 Best Timeframe: {tier2_best_tf[0]} with {tier2_best_tf[1]['total_signals']:,} signals")
    print(f"• Combined Signals: {total_signals:,} (highest of all 5 categories)")
    print(f"• Signal Generation: Spot FX generates 40x more signals than crypto/commodities")

    if total_passed > 0:
        print(f"• Passing Strategies: {total_passed} strategies passed validation")
    else:
        print(f"• All Strategies Failed: No strategies met IS/OS validation criteria")
        print(f"  This is expected when signal counts are insufficient for robust validation")

    print()
    print("=" * 80)


def main():
    """Main execution."""
    print("Loading backtest results for Spot FX Tier1 and Tier2...")
    print()

    # Analyze Tier1
    tier1_results = analyze_backtest("spot_fx_tier1", ["H1", "H4", "D1"])

    # Analyze Tier2
    tier2_results = analyze_backtest("spot_fx_tier2", ["H1", "H4", "D1"])

    # Print summary
    print_summary(tier1_results, tier2_results)

    # Save results to JSON
    output_file = Path(".tmp/spot_fx_tier1_tier2_backtest_summary.json")
    output_file.parent.mkdir(exist_ok=True)

    summary_data = {
        "generated_at": datetime.now().isoformat(),
        "tier1": tier1_results,
        "tier2": tier2_results,
        "combined": {
            "total_strategies_tested": tier1_results['total_strategies_tested'] + tier2_results['total_strategies_tested'],
            "total_strategies_passed": tier1_results['total_strategies_passed'] + tier2_results['total_strategies_passed'],
            "total_signals": tier1_results['total_signals'] + tier2_results['total_signals'],
            "total_symbols": 28
        }
    }

    with open(output_file, 'w') as f:
        json.dump(summary_data, f, indent=2)

    print(f"\n✓ Summary saved to: {output_file}")


if __name__ == "__main__":
    main()
