"""
FTMO Parameter Optimizer
Fine-tunes indicator parameters for discovered winning combinations.
Uses grid search with walk-forward validation.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from itertools import product
import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed

try:
    import MetaTrader5 as mt5
except ImportError:
    print("❌ MetaTrader5 package not installed")
    sys.exit(1)

# Import from discovery engine
from discovery_engine import (
    fetch_ohlcv, generate_signals, backtest_strategy, 
    get_timeframe_constant, check_ftmo_compliance
)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
OUTPUT_DIR = PROJECT_ROOT / "output" / "optimization_results"


def load_config(filename: str) -> dict:
    """Load a configuration file."""
    with open(CONFIG_DIR / filename, "r") as f:
        return json.load(f)


def generate_parameter_grid(indicators: List[str], indicators_config: dict) -> List[dict]:
    """Generate all parameter combinations for given indicators."""
    
    param_ranges = {}
    
    for ind in indicators:
        # Find indicator config
        for category in ["trend", "momentum", "volatility", "volume"]:
            if category not in indicators_config.get("indicators", {}):
                continue
            for ind_config in indicators_config["indicators"][category]:
                if ind_config["name"] == ind:
                    # Add all parameters for this indicator
                    for param_name, values in ind_config.get("params", {}).items():
                        key = f"{ind.lower()}_{param_name}"
                        param_ranges[key] = values if isinstance(values, list) else [values]
    
    if not param_ranges:
        return [{}]
    
    # Generate all combinations
    keys = list(param_ranges.keys())
    values = list(param_ranges.values())
    
    combinations = []
    for combo in product(*values):
        param_dict = dict(zip(keys, combo))
        combinations.append(param_dict)
    
    return combinations


def walk_forward_optimization(
    rates: np.ndarray,
    indicators: List[str],
    param_grid: List[dict],
    in_sample_pct: float = 0.7,
    windows: int = 3
) -> List[dict]:
    """Run walk-forward optimization."""
    
    total_bars = len(rates)
    window_size = total_bars // windows
    
    results_by_params = {}
    
    for window in range(windows):
        start_idx = window * window_size
        end_idx = min(start_idx + window_size, total_bars)
        
        window_rates = rates[start_idx:end_idx]
        
        # Split into in-sample and out-of-sample
        split_idx = int(len(window_rates) * in_sample_pct)
        is_rates = window_rates[:split_idx]
        oos_rates = window_rates[split_idx:]
        
        if len(oos_rates) < 100:
            continue
        
        # Test each parameter set
        for params in param_grid:
            param_key = json.dumps(params, sort_keys=True)
            
            # Optimize on in-sample
            signals = generate_signals(is_rates, indicators, params)
            is_result = backtest_strategy(is_rates, signals)
            
            if is_result.get("total_trades", 0) < 10:
                continue
            
            # Validate on out-of-sample
            signals = generate_signals(oos_rates, indicators, params)
            oos_result = backtest_strategy(oos_rates, signals)
            
            if param_key not in results_by_params:
                results_by_params[param_key] = {
                    "params": params,
                    "is_results": [],
                    "oos_results": []
                }
            
            results_by_params[param_key]["is_results"].append(is_result)
            results_by_params[param_key]["oos_results"].append(oos_result)
    
    # Aggregate results
    aggregated = []
    for param_key, data in results_by_params.items():
        if not data["oos_results"]:
            continue
        
        # Average OOS metrics
        oos_pf = np.mean([r.get("profit_factor", 0) for r in data["oos_results"]])
        oos_wr = np.mean([r.get("win_rate", 0) for r in data["oos_results"]])
        oos_sharpe = np.mean([r.get("sharpe_ratio", 0) for r in data["oos_results"]])
        oos_dd = np.mean([r.get("max_drawdown_pct", 100) for r in data["oos_results"]])
        
        # IS metrics for comparison
        is_pf = np.mean([r.get("profit_factor", 0) for r in data["is_results"]])
        
        # Robustness score: OOS/IS ratio (closer to 1 = more robust)
        robustness = oos_pf / is_pf if is_pf > 0 else 0
        
        aggregated.append({
            "params": data["params"],
            "is_profit_factor": round(is_pf, 2),
            "oos_profit_factor": round(oos_pf, 2),
            "oos_win_rate": round(oos_wr, 2),
            "oos_sharpe_ratio": round(oos_sharpe, 2),
            "oos_max_drawdown": round(oos_dd, 2),
            "robustness_ratio": round(robustness, 2),
            "windows_tested": len(data["oos_results"])
        })
    
    # Sort by a composite score (OOS PF * robustness)
    aggregated.sort(key=lambda x: x["oos_profit_factor"] * x["robustness_ratio"], reverse=True)
    
    return aggregated


def monte_carlo_validation(
    rates: np.ndarray,
    indicators: List[str],
    params: dict,
    simulations: int = 500
) -> dict:
    """Run Monte Carlo validation on optimized parameters."""
    
    # Generate signals with optimized params
    signals = generate_signals(rates, indicators, params)
    baseline = backtest_strategy(rates, signals)
    
    if not baseline.get("trades"):
        return {"error": "No trades"}
    
    trades = baseline["trades"]
    original_pnl = sum(t["pnl"] for t in trades)
    
    # Shuffle trade order
    pnl_distribution = []
    dd_distribution = []
    
    for _ in range(simulations):
        shuffled = np.random.permutation(trades).tolist()
        
        equity = 100000
        peak = equity
        max_dd = 0
        
        for trade in shuffled:
            equity += trade["pnl"]
            peak = max(peak, equity)
            dd = (peak - equity) / peak * 100
            max_dd = max(max_dd, dd)
        
        pnl_distribution.append(equity - 100000)
        dd_distribution.append(max_dd)
    
    return {
        "original_pnl": round(original_pnl, 2),
        "median_pnl": round(np.median(pnl_distribution), 2),
        "pnl_5th_percentile": round(np.percentile(pnl_distribution, 5), 2),
        "pnl_95th_percentile": round(np.percentile(pnl_distribution, 95), 2),
        "median_max_dd": round(np.median(dd_distribution), 2),
        "max_dd_95th_percentile": round(np.percentile(dd_distribution, 95), 2),
        "simulations": simulations
    }


def optimize_symbol(
    symbol: str,
    indicators: List[str],
    timeframe: str = "H1",
    max_params: int = 100
) -> dict:
    """Run full optimization for a symbol + indicator combo."""
    
    print(f"\n⚙️ Optimizing: {symbol} with {indicators}")
    print("-" * 50)
    
    # Initialize MT5
    if not mt5.initialize():
        print(f"❌ MT5 init failed")
        return {"error": "MT5 init failed"}
    
    # Load configs
    indicators_config = load_config("indicators.json")
    opt_config = load_config("optimization_params.json")
    
    # Fetch data
    tf_const = get_timeframe_constant(timeframe)
    rates = fetch_ohlcv(symbol, tf_const, 5000)
    
    if rates is None or len(rates) < 1000:
        print(f"❌ Insufficient data")
        mt5.shutdown()
        return {"error": "Insufficient data"}
    
    print(f"📊 Data: {len(rates)} bars")
    
    # Generate parameter grid
    param_grid = generate_parameter_grid(indicators, indicators_config)
    if len(param_grid) > max_params:
        # Random sampling if too many
        indices = np.random.choice(len(param_grid), max_params, replace=False)
        param_grid = [param_grid[i] for i in indices]
    
    print(f"🔧 Testing {len(param_grid)} parameter combinations")
    
    # Walk-forward optimization
    wf_results = walk_forward_optimization(
        rates, indicators, param_grid,
        in_sample_pct=opt_config["optimization"]["walk_forward"]["in_sample_pct"] / 100,
        windows=opt_config["optimization"]["walk_forward"]["windows"]
    )
    
    if not wf_results:
        print(f"❌ No valid parameter sets found")
        mt5.shutdown()
        return {"error": "No valid results"}
    
    print(f"✅ Found {len(wf_results)} valid parameter sets")
    
    # Get top 3 for Monte Carlo validation
    top_results = []
    for i, wf in enumerate(wf_results[:3]):
        print(f"\n🎲 Monte Carlo validation for param set #{i + 1}...")
        mc_result = monte_carlo_validation(
            rates, indicators, wf["params"],
            simulations=opt_config["optimization"]["monte_carlo"]["simulations"]
        )
        
        top_results.append({
            "rank": i + 1,
            "parameters": wf["params"],
            "walk_forward": wf,
            "monte_carlo": mc_result
        })
        
        print(f"   Median PnL: ${mc_result.get('median_pnl', 0):,.2f}")
        print(f"   95th %ile DD: {mc_result.get('max_dd_95th_percentile', 0):.1f}%")
    
    # Check FTMO compliance for best
    best = top_results[0]
    signals = generate_signals(rates, indicators, best["parameters"])
    final_bt = backtest_strategy(rates, signals)
    ftmo_ok = check_ftmo_compliance(final_bt, opt_config.get("scoring", {}))
    
    result = {
        "symbol": symbol,
        "timeframe": timeframe,
        "indicators": indicators,
        "optimization_timestamp": datetime.now().isoformat(),
        "best_parameters": top_results[0],
        "all_validated": top_results,
        "ftmo_compliant": ftmo_ok,
        "final_backtest": {
            "profit_factor": final_bt.get("profit_factor"),
            "win_rate": final_bt.get("win_rate"),
            "sharpe_ratio": final_bt.get("sharpe_ratio"),
            "max_drawdown": final_bt.get("max_drawdown_pct"),
            "total_trades": final_bt.get("total_trades")
        }
    }
    
    mt5.shutdown()
    return result


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Optimize indicator parameters")
    parser.add_argument("--symbol", type=str, required=True, help="Symbol to optimize")
    parser.add_argument("--indicators", type=str, nargs="+", required=True, help="Indicators to use")
    parser.add_argument("--timeframe", type=str, default="H1", help="Timeframe")
    parser.add_argument("--max-params", type=int, default=100, help="Max parameter combinations")
    args = parser.parse_args()
    
    result = optimize_symbol(
        symbol=args.symbol,
        indicators=args.indicators,
        timeframe=args.timeframe,
        max_params=args.max_params
    )
    
    if result.get("error"):
        print(f"\n❌ Optimization failed: {result['error']}")
        sys.exit(1)
    
    # Save results
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"{args.symbol}_{args.timeframe}_optimized.json"
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)
    
    print(f"\n💾 Results saved: {output_path}")
    print(f"\n🏆 Best Parameters:")
    print(json.dumps(result["best_parameters"]["parameters"], indent=2))
    print(f"\n📊 Final Backtest:")
    print(f"   Profit Factor: {result['final_backtest']['profit_factor']}")
    print(f"   Win Rate: {result['final_backtest']['win_rate']}%")
    print(f"   Sharpe Ratio: {result['final_backtest']['sharpe_ratio']}")
    print(f"   FTMO Compliant: {'✅' if result['ftmo_compliant'] else '❌'}")


if __name__ == "__main__":
    main()
