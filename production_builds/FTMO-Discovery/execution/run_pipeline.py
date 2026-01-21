"""
FTMO Discovery Orchestrator
Main entry point that runs the full discovery pipeline.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
import argparse

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
OUTPUT_DIR = PROJECT_ROOT / "output"


def load_config(filename: str) -> dict:
    """Load a configuration file."""
    with open(CONFIG_DIR / filename, "r") as f:
        return json.load(f)


def run_full_pipeline(
    top_n_instruments: int = 10,
    timeframes: list = None,
    test_mode: bool = False
):
    """Run the complete discovery and optimization pipeline."""
    
    print("\n" + "=" * 70)
    print("🚀 FTMO DISCOVERY & OPTIMIZATION PIPELINE")
    print(f"   Started: {datetime.now().isoformat()}")
    print("=" * 70)
    
    if timeframes is None:
        timeframes = ["H1"]
    
    # Step 1: Health Check
    print("\n📋 Step 1: Health Check")
    print("-" * 50)
    from health_check import run_health_check
    if not run_health_check():
        print("❌ Health check failed. Aborting.")
        return False
    
    # Step 2: Scan Symbols
    print("\n📋 Step 2: Symbol Scanning")
    print("-" * 50)
    from scan_ftmo_symbols import scan_all_ftmo_symbols
    scan_results = scan_all_ftmo_symbols()
    if scan_results.get("error"):
        print("❌ Symbol scan failed. Aborting.")
        return False
    
    # Step 3: Score Instruments
    print("\n📋 Step 3: Instrument Scoring")
    print("-" * 50)
    from score_instruments import score_all_instruments
    score_results = score_all_instruments()
    if score_results.get("error"):
        print("❌ Scoring failed. Aborting.")
        return False
    
    # Get top instruments
    top_instruments = score_results["rankings"][:top_n_instruments]
    symbols = [inst["symbol"] for inst in top_instruments]
    
    print(f"\n🎯 Selected {len(symbols)} instruments for discovery:")
    for inst in top_instruments:
        print(f"   {inst['symbol']} (Score: {inst['composite_score']:.1f})")
    
    # Step 4: Discovery per symbol x timeframe
    print("\n📋 Step 4: Indicator Discovery")
    print("-" * 50)
    from discovery_engine import run_discovery
    
    all_discoveries = []
    
    for symbol in symbols:
        for tf in timeframes:
            print(f"\n🔍 Discovering: {symbol} @ {tf}")
            results = run_discovery(
                symbol=symbol,
                timeframe=tf,
                test_mode=test_mode,
                max_combos=30 if test_mode else 100
            )
            
            if results:
                # Keep top 3 per symbol/tf
                all_discoveries.extend(results[:3])
    
    print(f"\n✅ Found {len(all_discoveries)} promising combinations")
    
    # Step 5: Optimize top discoveries
    print("\n📋 Step 5: Parameter Optimization")
    print("-" * 50)
    from optimizer import optimize_symbol
    
    optimized_results = []
    
    # Filter to PF > 1.3 before optimization
    to_optimize = [d for d in all_discoveries if d.get("profit_factor", 0) > 1.3]
    to_optimize = to_optimize[:20]  # Limit optimization count
    
    for discovery in to_optimize:
        print(f"\n⚙️ Optimizing: {discovery['symbol']} - {discovery['indicators']}")
        
        result = optimize_symbol(
            symbol=discovery["symbol"],
            indicators=discovery["indicators"],
            timeframe=discovery["timeframe"],
            max_params=50 if test_mode else 100
        )
        
        if not result.get("error"):
            optimized_results.append(result)
    
    # Step 6: Generate Final Report
    print("\n📋 Step 6: Final Report")
    print("-" * 50)
    
    report = {
        "pipeline_timestamp": datetime.now().isoformat(),
        "instruments_scanned": scan_results["summary"]["total_found"],
        "instruments_scored": top_n_instruments,
        "discoveries_found": len(all_discoveries),
        "optimizations_run": len(optimized_results),
        "ftmo_compliant_count": len([r for r in optimized_results if r.get("ftmo_compliant")]),
        "top_strategies": []
    }
    
    # Sort by profit factor
    optimized_results.sort(
        key=lambda x: x.get("final_backtest", {}).get("profit_factor", 0),
        reverse=True
    )
    
    for i, opt in enumerate(optimized_results[:10], 1):
        report["top_strategies"].append({
            "rank": i,
            "symbol": opt["symbol"],
            "timeframe": opt["timeframe"],
            "indicators": opt["indicators"],
            "profit_factor": opt["final_backtest"]["profit_factor"],
            "win_rate": opt["final_backtest"]["win_rate"],
            "sharpe_ratio": opt["final_backtest"]["sharpe_ratio"],
            "max_drawdown": opt["final_backtest"]["max_drawdown"],
            "ftmo_compliant": opt["ftmo_compliant"],
            "best_params": opt["best_parameters"]["parameters"]
        })
    
    # Save report
    report_path = OUTPUT_DIR / "reports" / f"pipeline_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print("\n" + "=" * 70)
    print("📊 PIPELINE COMPLETE - SUMMARY")
    print("=" * 70)
    print(f"   Instruments scanned:  {report['instruments_scanned']}")
    print(f"   Top instruments:      {report['instruments_scored']}")
    print(f"   Discoveries found:    {report['discoveries_found']}")
    print(f"   Optimizations run:    {report['optimizations_run']}")
    print(f"   FTMO compliant:       {report['ftmo_compliant_count']}")
    
    print(f"\n🏆 Top 5 Strategies:")
    for strat in report["top_strategies"][:5]:
        emoji = "✅" if strat["ftmo_compliant"] else "❌"
        print(f"   {strat['rank']}. {strat['symbol']} {strat['timeframe']} {strat['indicators']}")
        print(f"      PF: {strat['profit_factor']:.2f} | WR: {strat['win_rate']:.1f}% | Sharpe: {strat['sharpe_ratio']:.2f} {emoji}")
    
    print(f"\n💾 Full report: {report_path}")
    
    return True


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Run FTMO Discovery Pipeline")
    parser.add_argument("--top-n", type=int, default=10, help="Top N instruments to analyze")
    parser.add_argument("--timeframes", type=str, nargs="+", default=["H1"], help="Timeframes to test")
    parser.add_argument("--test-mode", action="store_true", help="Run in test mode (faster)")
    args = parser.parse_args()
    
    success = run_full_pipeline(
        top_n_instruments=args.top_n,
        timeframes=args.timeframes,
        test_mode=args.test_mode
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
