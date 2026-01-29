"""
Generate Workflow-Compliant Report
Transforms discovery + backtest outputs into the schema defined in .agent/workflows/discovery.md

Output Schema:
[
  {
    "symbol": "...",
    "discovery": {"bars_tested": int, "trades": int, "win_rate": float, "error": null},
    "strategy": {"bars_tested": int, "trades": int, "win_rate": float, "profit_factor": float,
                 "sharpe_ratio": float, "pl_percent": float, "drawdown": float, "error": null}
  }
]
"""
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List


def load_json(filepath: Path) -> Optional[dict]:
    """Load JSON data safely."""
    if not filepath.exists():
        return None
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        return None


def find_backtest_result(backtest_data: dict, symbol: str, strategy: dict) -> Optional[dict]:
    """Find matching backtest result for a discovery strategy."""
    if not backtest_data:
        return None

    results = backtest_data.get('results', [])
    for r in results:
        if r.get('symbol') == symbol:
            # Match by trigger name if available
            if r.get('trigger') == strategy.get('trigger', {}).get('name'):
                return r

    # Fallback: return first matching symbol
    for r in results:
        if r.get('symbol') == symbol:
            return r

    return None


def map_backtest_to_schema(result: dict) -> dict:
    """Map backtest result fields to workflow schema."""
    return {
        "bars_tested": result.get('bars_tested', 0),
        "trades": result.get('trades', 0),
        "win_rate": result.get('win_rate', 0.0),
        "profit_factor": result.get('profit_factor', 0.0),
        "sharpe_ratio": result.get('sharpe_ratio', 0.0),
        "pl_percent": result.get('pl_percent', result.get('total_pips', 0.0)),
        "drawdown": result.get('drawdown', result.get('max_drawdown_pct', 0.0)),
        "error": None
    }


def generate_workflow_report(category: str, timeframe: str, base_path: Path = None) -> List[dict]:
    """Generate workflow-compliant report from discovery + backtest results."""

    if base_path is None:
        base_path = Path(__file__).parent.parent

    # Load sources
    discovery_file = base_path / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"
    backtest_file = base_path / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"

    discovery_data = load_json(discovery_file)
    backtest_data = load_json(backtest_file)

    if not discovery_data:
        print(f"No discovery data found at {discovery_file}")
        return []

    # Build unified report
    report = []
    strategies = discovery_data.get('strategies', [])

    for strategy in strategies:
        symbol = strategy['symbol']

        # Find matching backtest result
        backtest_result = find_backtest_result(backtest_data, symbol, strategy)

        # Build discovery section from strategy candidate
        discovery_section = {
            "bars_tested": strategy.get('discovery_bars_tested', 0),
            "signals": strategy.get('discovery_signals', strategy.get('discovery_trades', 0)),  # Use signals, fallback to old name
            "favorable_rate": strategy.get('discovery_favorable_rate', strategy.get('discovery_win_rate', 0.0)),  # Use favorable_rate, fallback to old name
            "error": None
        }

        # Build strategy section from backtest result
        if backtest_result:
            strategy_section = map_backtest_to_schema(backtest_result)
        else:
            strategy_section = {
                "bars_tested": 0,
                "trades": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "sharpe_ratio": 0.0,
                "pl_percent": 0.0,
                "drawdown": 0.0,
                "error": "No backtest result"
            }

        entry = {
            "symbol": symbol,
            "timeframe": timeframe,
            "discovery": discovery_section,
            "strategy": strategy_section
        }
        report.append(entry)

    # Save report
    output_dir = base_path / "output" / "workflow_reports"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"discovery_report_{category}_{timeframe}.json"

    output = {
        "generated": datetime.now().isoformat(),
        "category": category,
        "timeframe": timeframe,
        "total_entries": len(report),
        "report": report
    }

    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"Generated workflow report: {output_file}")
    print(f"  Entries: {len(report)}")

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Workflow-Compliant Report")
    parser.add_argument('--category', type=str, required=True, help='Asset category')
    parser.add_argument('--timeframe', type=str, required=True, help='H1, H4, or D1')
    args = parser.parse_args()

    generate_workflow_report(args.category, args.timeframe)
