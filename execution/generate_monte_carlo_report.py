"""
Generate comprehensive Monte Carlo stress test reports from backtest results.

This script reads backtest result JSON files and generates detailed reports
on Monte Carlo stress testing metrics including:
- Robustness scores (trade shuffle, equity randomization, parameter noise)
- Worst-case drawdown estimates (95%, 99% confidence)
- Risk of ruin statistics
- Confidence intervals for key metrics

Usage:
    python execution/generate_monte_carlo_report.py --file <path_to_results.json>
    python execution/generate_monte_carlo_report.py --category <category> --timeframe <H1|H4|D1>
    python execution/generate_monte_carlo_report.py --latest  # Show most recent results
"""
import json
import pandas as pd
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime


def load_backtest_results(file_path: str) -> Dict[str, Any]:
    """Load backtest results from JSON file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Results file not found: {file_path}")

    with open(path, "r") as f:
        return json.load(f)


def extract_monte_carlo_metrics(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract Monte Carlo metrics from backtest results.

    Returns a list of records with both standard and Monte Carlo metrics.
    """
    records = []

    for result in results.get("results", []):
        record = {
            "symbol": result.get("symbol"),
            "timeframe": result.get("timeframe"),
            "trigger": result.get("trigger"),
            "confirmation": result.get("confirmation"),
            "baseline": result.get("baseline"),
            "volume": result.get("volume"),
            "exit": result.get("exit"),
            "trades": result.get("trades", 0),
            "win_rate": result.get("win_rate", 0.0),
            "profit_factor": result.get("profit_factor", 0.0),
            "max_drawdown_pct": result.get("max_drawdown_pct", 0.0),
        }

        # Extract Monte Carlo metrics if available
        mc_metrics = result.get("monte_carlo", {})
        if mc_metrics:
            record["robustness_score"] = mc_metrics.get("robustness_score", 0.0)
            record["trade_shuffle_score"] = mc_metrics.get("trade_shuffle_score", 0.0)
            record["equity_randomization_score"] = mc_metrics.get("equity_randomization_score", 0.0)
            record["parameter_noise_score"] = mc_metrics.get("parameter_noise_score", 0.0)
            record["overall_risk_of_ruin"] = mc_metrics.get("overall_risk_of_ruin", 1.0)
            record["worst_max_drawdown"] = mc_metrics.get("worst_max_drawdown", 1.0)
            record["recommendation"] = mc_metrics.get("recommendation", "unknown")

            # Worst-case drawdown estimates
            wc_dd = mc_metrics.get("worst_case_drawdown", {})
            record["wc_drawdown_95pct"] = wc_dd.get("wc_drawdown_95pct", 0.0)
            record["wc_drawdown_99pct"] = wc_dd.get("wc_drawdown_99pct", 0.0)

            # Trade shuffle confidence intervals
            shuffle_ci = mc_metrics.get("trade_shuffle_ci", {})
            record["shuffle_95pct_ci_lower"] = shuffle_ci.get("max_dd_95pct_ci", [0, 0])[0]
            record["shuffle_95pct_ci_upper"] = shuffle_ci.get("max_dd_95pct_ci", [0, 0])[1]
            record["shuffle_99pct_ci_lower"] = shuffle_ci.get("max_dd_99pct_ci", [0, 0])[0]
            record["shuffle_99pct_ci_upper"] = shuffle_ci.get("max_dd_99pct_ci", [0, 0])[1]
        else:
            # Set default values for strategies without Monte Carlo data
            record["robustness_score"] = None
            record["trade_shuffle_score"] = None
            record["equity_randomization_score"] = None
            record["parameter_noise_score"] = None
            record["overall_risk_of_ruin"] = None
            record["worst_max_drawdown"] = None
            record["recommendation"] = None
            record["wc_drawdown_95pct"] = None
            record["wc_drawdown_99pct"] = None
            record["shuffle_95pct_ci_lower"] = None
            record["shuffle_95pct_ci_upper"] = None
            record["shuffle_99pct_ci_lower"] = None
            record["shuffle_99pct_ci_upper"] = None

        records.append(record)

    return records


def format_percentage(value: Optional[float], decimals: int = 1) -> str:
    """Format float as percentage string."""
    if value is None:
        return "N/A"
    return f"{value * 100:.{decimals}f}%"


def format_score(value: Optional[float], decimals: int = 1) -> str:
    """Format score value."""
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}"


def format_confidence_interval(lower: Optional[float], upper: Optional[float]) -> str:
    """Format confidence interval as [lower, upper]."""
    if lower is None or upper is None:
        return "N/A"
    return f"[{lower * 100:.1f}%, {upper * 100:.1f}%]"


def print_summary_statistics(df: pd.DataFrame, has_mc_data: bool):
    """Print summary statistics across all strategies."""
    print("\n" + "=" * 80)
    print("MONTE CARLO STRESS TEST REPORT")
    print("=" * 80)

    print(f"\nTotal Strategies Analyzed: {len(df)}")
    print(f"Timeframe: {df['timeframe'].iloc[0] if not df.empty else 'N/A'}")

    if has_mc_data:
        mc_count = df["robustness_score"].notna().sum()
        print(f"Strategies with Monte Carlo Data: {mc_count}/{len(df)}")

    print("\n--- Standard Backtest Metrics ---")
    print(f"Average Win Rate: {format_percentage(df['win_rate'].mean())}")
    print(f"Average Profit Factor: {df['profit_factor'].mean():.2f}")
    print(f"Average Max Drawdown: {format_percentage(df['max_drawdown_pct'].mean())}")
    print(f"Total Trades: {df['trades'].sum()}")


def print_robustness_summary(df: pd.DataFrame, has_mc_data: bool):
    """Print robustness score summary."""
    if not has_mc_data:
        print("\n--- Monte Carlo Metrics ---")
        print("No Monte Carlo data available in these results.")
        print("Run backtest with enhanced Monte Carlo to see these metrics.")
        return

    mc_df = df[df["robustness_score"].notna()]

    if mc_df.empty:
        print("\n--- Monte Carlo Metrics ---")
        print("No Monte Carlo data available in these results.")
        return

    print("\n--- Robustness Scores ---")
    print(f"Average Overall Robustness: {format_score(mc_df['robustness_score'].mean())}/100")
    print(f"  - Trade Shuffle: {format_score(mc_df['trade_shuffle_score'].mean())}/100")
    print(f"  - Equity Randomization: {format_score(mc_df['equity_randomization_score'].mean())}/100")
    print(f"  - Parameter Noise: {format_score(mc_df['parameter_noise_score'].mean())}/100")

    print("\n--- Risk Analysis ---")
    print(f"Average Risk of Ruin: {format_percentage(mc_df['overall_risk_of_ruin'].mean())}")
    print(f"Worst Max Drawdown (avg): {format_percentage(mc_df['worst_max_drawdown'].mean())}")

    print("\n--- Worst-Case Drawdown Estimates ---")
    print(f"95% Confidence: {format_percentage(mc_df['wc_drawdown_95pct'].mean())}")
    print(f"99% Confidence: {format_percentage(mc_df['wc_drawdown_99pct'].mean())}")

    print("\n--- Recommendation Distribution ---")
    rec_counts = mc_df["recommendation"].value_counts()
    for rec, count in rec_counts.items():
        pct = count / len(mc_df) * 100
        print(f"  {rec.capitalize()}: {count} strategies ({pct:.1f}%)")


def print_top_performers(df: pd.DataFrame, has_mc_data: bool, top_n: int = 5):
    """Print top performing strategies by robustness score."""
    if not has_mc_data:
        return

    mc_df = df[df["robustness_score"].notna()].copy()

    if mc_df.empty:
        return

    mc_df = mc_df.sort_values("robustness_score", ascending=False)

    print(f"\n--- Top {min(top_n, len(mc_df))} Strategies by Robustness Score ---")

    for idx, row in mc_df.head(top_n).iterrows():
        print(f"\n{row['symbol']} - {row['timeframe']}")
        print(f"  Strategy: {row['trigger']} + {row['confirmation']} + {row['baseline']} + {row['volume']}")
        print(f"  Robustness: {format_score(row['robustness_score'])}/100 ({row['recommendation'].capitalize()})")
        print(f"  Win Rate: {format_percentage(row['win_rate'])} | Profit Factor: {row['profit_factor']:.2f}")
        print(f"  Risk of Ruin: {format_percentage(row['overall_risk_of_ruin'])}")
        print(f"  WC DD (95%): {format_percentage(row['wc_drawdown_95pct'])} | WC DD (99%): {format_percentage(row['wc_drawdown_99pct'])}")


def print_risk_alerts(df: pd.DataFrame, has_mc_data: bool):
    """Print risk alerts for strategies with concerning metrics."""
    if not has_mc_data:
        return

    mc_df = df[df["robustness_score"].notna()].copy()

    if mc_df.empty:
        return

    print("\n--- Risk Alerts ---")

    # High risk of ruin
    high_ror = mc_df[mc_df["overall_risk_of_ruin"] > 0.20]
    if not high_ror.empty:
        print(f"\n⚠️  HIGH RISK OF RUIN (>20%): {len(high_ror)} strategies")
        for _, row in high_ror.head(3).iterrows():
            print(f"  - {row['symbol']}: {format_percentage(row['overall_risk_of_ruin'])}")

    # Poor robustness
    poor_robustness = mc_df[mc_df["robustness_score"] < 40]
    if not poor_robustness.empty:
        print(f"\n⚠️  POOR ROBUSTNESS (<40/100): {len(poor_robustness)} strategies")
        for _, row in poor_robustness.head(3).iterrows():
            print(f"  - {row['symbol']}: {format_score(row['robustness_score'])}/100")

    # Extreme worst-case drawdown
    extreme_wc_dd = mc_df[mc_df["wc_drawdown_99pct"] > 0.50]
    if not extreme_wc_dd.empty:
        print(f"\n⚠️  EXTREME WC DD AT 99% (>50%): {len(extreme_wc_dd)} strategies")
        for _, row in extreme_wc_dd.head(3).iterrows():
            print(f"  - {row['symbol']}: {format_percentage(row['wc_drawdown_99pct'])}")


def print_detailed_table(df: pd.DataFrame, has_mc_data: bool):
    """Print detailed table of all strategies."""
    print("\n--- Detailed Strategy Results ---")

    if not has_mc_data:
        # Print simplified table without Monte Carlo data
        display_cols = ["symbol", "timeframe", "trigger", "trades", "win_rate", "profit_factor"]
        display_df = df[display_cols].copy()
        display_df["win_rate"] = display_df["win_rate"].apply(format_percentage)
        print(display_df.to_string(index=False))
    else:
        # Print full table with Monte Carlo metrics
        mc_df = df[df["robustness_score"].notna()].copy()

        if mc_df.empty:
            print("No Monte Carlo data available.")
            return

        display_cols = [
            "symbol", "timeframe", "trades", "win_rate", "profit_factor",
            "robustness_score", "overall_risk_of_ruin", "wc_drawdown_95pct",
            "wc_drawdown_99pct", "recommendation"
        ]

        display_df = mc_df[display_cols].copy()
        display_df["win_rate"] = display_df["win_rate"].apply(format_percentage)
        display_df["robustness_score"] = display_df["robustness_score"].apply(
            lambda x: f"{x:.1f}/100" if pd.notna(x) else "N/A"
        )
        display_df["overall_risk_of_ruin"] = display_df["overall_risk_of_ruin"].apply(format_percentage)
        display_df["wc_drawdown_95pct"] = display_df["wc_drawdown_95pct"].apply(format_percentage)
        display_df["wc_drawdown_99pct"] = display_df["wc_drawdown_99pct"].apply(format_percentage)

        print(display_df.to_string(index=False))


def find_latest_results() -> Optional[str]:
    """Find the most recent backtest results file."""
    reports_dir = Path("StrategyFactory/reports")
    if not reports_dir.exists():
        return None

    # Get all backtest_results_*.json files
    result_files = list(reports_dir.glob("backtest_results_*.json"))

    if not result_files:
        return None

    # Sort by modification time, most recent first
    result_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return str(result_files[0])


def find_results_by_category_timeframe(category: str, timeframe: str) -> Optional[str]:
    """Find backtest results file by category and timeframe."""
    reports_dir = Path("StrategyFactory/reports")
    if not reports_dir.exists():
        return None

    # Try different naming patterns
    patterns = [
        f"backtest_results_{category}_{timeframe}.json",
        f"backtest_results_{category.lower()}_{timeframe}.json",
    ]

    for pattern in patterns:
        path = reports_dir / pattern
        if path.exists():
            return str(path)

    return None


def main():
    """Main entry point for Monte Carlo report generation."""
    parser = argparse.ArgumentParser(
        description="Generate Monte Carlo stress test reports from backtest results"
    )
    parser.add_argument(
        "--file",
        type=str,
        help="Path to specific backtest results JSON file"
    )
    parser.add_argument(
        "--category",
        type=str,
        help="Category name (e.g., crypto, spot_fx_tier1, commodities)"
    )
    parser.add_argument(
        "--timeframe",
        type=str,
        choices=["H1", "H4", "D1"],
        help="Timeframe filter"
    )
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Use the most recent backtest results file"
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top performers to show (default: 5)"
    )

    args = parser.parse_args()

    # Determine which file to use
    file_path = None

    if args.file:
        file_path = args.file
    elif args.category and args.timeframe:
        file_path = find_results_by_category_timeframe(args.category, args.timeframe)
        if not file_path:
            print(f"Error: No results found for category '{args.category}' and timeframe '{args.timeframe}'")
            return
    elif args.latest:
        file_path = find_latest_results()
        if not file_path:
            print("Error: No backtest results files found")
            return
    else:
        print("Error: Must specify --file, --category with --timeframe, or --latest")
        parser.print_help()
        return

    # Load results
    try:
        results = load_backtest_results(file_path)
        print(f"Loaded results from: {file_path}")
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON file - {e}")
        return

    # Extract metrics
    records = extract_monte_carlo_metrics(results)

    if not records:
        print("No strategy results found in file.")
        return

    # Create DataFrame
    df = pd.DataFrame(records)

    # Check if Monte Carlo data exists
    has_mc_data = df["robustness_score"].notna().any()

    # Print report sections
    print_summary_statistics(df, has_mc_data)
    print_robustness_summary(df, has_mc_data)
    print_top_performers(df, has_mc_data, top_n=args.top)
    print_risk_alerts(df, has_mc_data)
    print_detailed_table(df, has_mc_data)

    print("\n" + "=" * 80)
    print("Report generated successfully")
    print("=" * 80)


if __name__ == "__main__":
    main()
