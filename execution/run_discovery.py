"""
Unified Discovery Pipeline
Single entry point for all NNFX discovery workflows.

Usage:
    # Full discovery for a category (all timeframes)
    python execution/run_discovery.py --category crypto

    # Specific timeframe
    python execution/run_discovery.py --category crypto --timeframe H1

    # With Strategy Factory backtest
    python execution/run_discovery.py --category crypto --run-backtest

    # Single symbol (advanced)
    python execution/run_discovery.py --symbol BTCF26.sim --timeframe H4

Categories: crypto, commodities, indices, spot_fx_tier1, spot_fx_tier2, spot_fx_tier3, spot_fx_tier4
"""
import subprocess
import sys
import argparse
import logging
import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

# Lazy import for pandas (only needed for metrics printing)
_pandas = None
def _get_pandas():
    global _pandas
    if _pandas is None:
        try:
            import pandas as pd
            _pandas = pd
        except ImportError:
            logger.warning("pandas not available, metrics summary will be limited")
            _pandas = False
    return _pandas

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("UnifiedDiscovery")

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "DiscoveryEngine"))

# Add user site-packages to path (for MetaTrader5 and other user-installed packages)
import site
user_site = site.getusersitepackages()
if user_site and user_site not in sys.path:
    sys.path.append(user_site)

# Conditional import for health_check (not needed for dry-run)
_health_check = None
def _get_health_check():
    global _health_check
    if _health_check is None:
        try:
            from DiscoveryEngine import health_check
            _health_check = health_check
        except ImportError as e:
            logger.warning(f"health_check not available: {e}")
            _health_check = False
    return _health_check

# Import symbol normalization utilities
try:
    from execution.symbol_config import get_canonical_symbols, get_canonical_symbol
    _SYMBOL_NORMALIZATION_AVAILABLE = True
except ImportError:
    logger.warning("symbol_config not available, symbol normalization disabled")
    _SYMBOL_NORMALIZATION_AVAILABLE = False


def get_subprocess_env() -> Dict[str, str]:
    """Get environment dict for subprocess with user site-packages enabled."""
    env = os.environ.copy()

    # Ensure user site-packages are enabled by removing PYTHONNOUSERSITE
    if 'PYTHONNOUSERSITE' in env:
        del env['PYTHONNOUSERSITE']

    # Add user site-packages and project paths to PYTHONPATH
    paths_to_add = [
        user_site,
        str(PROJECT_ROOT),
        str(PROJECT_ROOT / "DiscoveryEngine"),
        str(PROJECT_ROOT / "StrategyFactory")
    ]

    pythonpath = env.get('PYTHONPATH', '')
    for path in paths_to_add:
        if path and path not in pythonpath:
            if pythonpath:
                pythonpath = f"{path}{os.pathsep}{pythonpath}"
            else:
                pythonpath = path

    env['PYTHONPATH'] = pythonpath

    return env


# =============================================================================
# INDICATOR DEFINITIONS (absorbed from deep_discovery_utils.py)
# =============================================================================

MOMENTUM_INDICATORS = [
    {"name": "CCI", "signal_type": "cross_zero", "param_ranges": {"period": [14, 28, 2]}},
    {"name": "TRIX", "signal_type": "cross_zero", "param_ranges": {"period": [9, 21, 2]}},
    {"name": "ImpulseMACD", "signal_type": "cross_zero", "param_ranges": {"fast": [12], "slow": [26], "signal": [9]}},
    {"name": "FisherTransform", "signal_type": "cross_zero", "param_ranges": {"period": [8, 16, 2]}},
    {"name": "AwesomeOscillator", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "Momentum", "signal_type": "cross_zero", "param_ranges": {"period": [10, 20, 2]}},
    {"name": "ROC", "signal_type": "cross_zero", "param_ranges": {"period": [9, 21, 3]}},
    {"name": "PPO", "signal_type": "cross_zero", "param_ranges": {"fast": [12], "slow": [26]}},
    {"name": "Aroon", "signal_type": "cross_zero", "param_ranges": {"period": [14, 25, 1]}},
    {"name": "DMI", "signal_type": "cross_zero", "param_ranges": {"period": [14, 30, 4]}},
    {"name": "Vortex", "signal_type": "cross_zero", "param_ranges": {"period": [14, 28, 2]}},
    {"name": "ElderRayBull", "signal_type": "cross_zero", "param_ranges": {"period": [13]}},
    {"name": "ElderRayBear", "signal_type": "cross_zero", "param_ranges": {"period": [13]}},
    {"name": "KlingerOscillator", "signal_type": "cross_zero", "param_ranges": {}},
    {"name": "VolumeOscillator", "signal_type": "cross_zero", "param_ranges": {"fast": [5], "slow": [10]}},
    {"name": "SchaffTrend", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"cycle": [10], "fast": [23], "slow": [50]}},
    {"name": "SchaffTrendCycle", "signal_type": "cross_level", "threshold": 0, "param_ranges": {"period": [10], "fast": [23], "slow": [50]}},
    {"name": "Stochastic", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"k_period": [14, 30, 4]}},
    {"name": "WilliamsR", "signal_type": "cross_level", "threshold": -50, "param_ranges": {"period": [14, 28, 2]}},
    {"name": "QQE", "signal_type": "threshold", "threshold": 50, "param_ranges": {"period": [14, 28, 2]}},
    {"name": "MFI", "signal_type": "cross_level", "threshold": 50, "param_ranges": {"period": [14, 28, 2]}},
    {"name": "CMF", "signal_type": "cross_zero", "param_ranges": {"period": [20, 40, 5]}},
    {"name": "UltimateOscillator", "signal_type": "cross_level", "threshold": 50, "param_ranges": {}},
]

BASELINE_INDICATORS = [
    {"name": "SMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "EMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "ALMA", "param_ranges": {"period": [50, 200, 25], "sigma": [6], "offset": [0.85]}},
    {"name": "JMA", "param_ranges": {"period": [50, 200, 25], "phase": [0]}},
    {"name": "TEMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "DEMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "KAMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "HullMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "ZLEMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "T3", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "VWMA", "param_ranges": {"period": [50, 200, 25]}},
    {"name": "SMMA", "param_ranges": {"period": [50, 200, 25]}},
]

VOLUME_INDICATORS = [
    {"name": "ATR", "signal_type": "threshold", "threshold": 0.0001, "param_ranges": {"period": [14]}},
    {"name": "ADX", "signal_type": "threshold", "threshold": 25, "param_ranges": {"period": [14]}},
    {"name": "WAE", "signal_type": "threshold", "threshold": 0, "param_ranges": {"sensitivity": [150]}},
    {"name": "WaddahAttarExplosion", "signal_type": "threshold", "threshold": 0, "param_ranges": {"sensitivity": [150]}},
    {"name": "OBV", "signal_type": "threshold", "threshold": 0, "param_ranges": {}},
    {"name": "BBWidth", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "KeltnerWidth", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "DonchianWidth", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "ChaikinVolatility", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [10]}},
    {"name": "HistoricalVolatility", "signal_type": "threshold", "threshold": 0, "param_ranges": {"period": [20]}},
    {"name": "MFI", "signal_type": "threshold", "threshold": 50, "param_ranges": {"period": [14]}},
]


# =============================================================================
# CATEGORY SYMBOL MAPPINGS
# =============================================================================

CATEGORY_SYMBOLS = {
    "test": ["CADCHF"],
    "crypto": ["BTCF26"],
    "commodities": ["XAUG26", "XAUJ26", "USOILH26"],
    "indices": ["US500H26", "US100H26", "US30H26"],
    "spot_fx_tier1": [
        "EURUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "AUDCAD",
        "USDSEK", "AUDCHF", "CADCHF", "EURAUD", "EURCAD", "EURCHF",
        "EURNZD", "EURSEK", "NZDCAD", "NZDCHF"
    ],
    "spot_fx_tier2": [
        "GBPAUD", "GBPCAD", "GBPJPY", "GBPNZD", "GBPUSD", "GBPCHF",
        "EURGBP", "EURJPY", "AUDJPY", "CADJPY", "CHFJPY", "NZDJPY"
    ],
    "spot_fx_tier3": ["EURNOK", "USDZAR", "USDNOK"],
    "spot_fx_tier4": ["USDMXN"],
}

# Locked defaults (not exposed via CLI)
DEFAULT_BARS = 5000
DEFAULT_FORWARD_BARS = 14
DEFAULT_TOP_N = 20


def get_symbol_suffix() -> str:
    """Load symbol suffix from env_config.json"""
    try:
        env_config_path = PROJECT_ROOT / "execution" / "env_config.json"
        if env_config_path.exists():
            with open(env_config_path, 'r') as f:
                cfg = json.load(f)
                curr = cfg.get("current_environment", "local")
                return cfg.get("environments", {}).get(curr, {}).get("symbol_suffix", "")
    except Exception:
        pass
    return ""


def generate_config(stage: str, category: str, timeframe: str,
                    symbols: List[str] = None, data_count: int = DEFAULT_BARS,
                    normalize_symbols: bool = True) -> str:
    """Generate config file for a discovery stage. Returns path to config file."""

    # Select indicator set
    if stage in ['trigger', 'confirmation']:
        indicators = MOMENTUM_INDICATORS
    elif stage == 'baseline':
        indicators = BASELINE_INDICATORS
    elif stage == 'volume':
        indicators = VOLUME_INDICATORS
    else:
        raise ValueError(f"Unknown stage: {stage}")

    # Determine symbols
    if not symbols:
        symbols = CATEGORY_SYMBOLS.get(category, ["EURUSD"])
        # Apply suffix if needed
        suffix = get_symbol_suffix()
        if suffix and not any(s.endswith(suffix) for s in symbols):
            symbols = [f"{s}{suffix}" if not s.endswith('.sim') else s for s in symbols]

    # Normalize symbols to canonical names (for consistent discovery results)
    original_symbols = list(symbols)  # Keep original for logging
    if normalize_symbols and _SYMBOL_NORMALIZATION_AVAILABLE:
        symbols = get_canonical_symbols(symbols)
        if symbols != original_symbols:
            logger.info(f"  Normalized symbols: {original_symbols} -> {symbols}")
            logger.info(f"  Using canonical symbols for discovery consistency")

    # Config key based on stage
    key_map = {
        'trigger': 'indicators',
        'confirmation': 'confirmations',
        'baseline': 'baselines',
        'volume': 'volumes'
    }
    key = key_map.get(stage, 'indicators')

    # Build config
    config = {
        "description": f"Discovery {stage.upper()} - {category} {timeframe}",
        "symbol_settings": {
            "symbols": symbols,
            "timeframe": timeframe,
            "data_count": data_count,
            "forward_bars": DEFAULT_FORWARD_BARS
        },
        "output_file": f"{stage}_analysis_{category}_{timeframe}.json",
        "top_n_per_symbol": DEFAULT_TOP_N,
        key: indicators
    }

    # Add stage dependencies
    if stage == 'confirmation':
        config['trigger_results_file'] = f"trigger_analysis_{category}_{timeframe}.json"
    elif stage == 'baseline':
        config['confirmation_results_file'] = f"confirmation_analysis_{category}_{timeframe}.json"
    elif stage == 'volume':
        config['baseline_results_file'] = f"baseline_analysis_{category}_{timeframe}.json"

    # Write to temp directory
    config_dir = PROJECT_ROOT / ".tmp" / "configs"
    config_dir.mkdir(parents=True, exist_ok=True)

    filename = f"discovery_{stage}_{category}_{timeframe}.json"
    file_path = config_dir / filename

    with open(file_path, 'w') as f:
        json.dump(config, f, indent=4)

    return str(file_path)


def run_stage(config_path: str, script: str, description: str) -> bool:
    """Run a single discovery stage."""
    logger.info(f"  Running: {description}")

    cmd = [sys.executable, f"DiscoveryEngine/{script}", "--config", str(config_path)]
    env = get_subprocess_env()

    try:
        subprocess.run(cmd, check=True, cwd=PROJECT_ROOT, env=env)
        logger.info(f"  ✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"  ❌ {description} failed: {e.returncode}")
        return False


def run_4stage_pipeline(category: str, timeframe: str, symbols: List[str] = None) -> Dict:
    """Run complete 4-stage NNFX pipeline."""

    logger.info(f"\n{'='*60}")
    logger.info(f"DISCOVERY: {category.upper()} | TIMEFRAME: {timeframe}")
    logger.info(f"{'='*60}")

    stages = [
        ("main_trigger_analyzer.py", "trigger", "Stage 1: Trigger Discovery"),
        ("main_confirmation_analyzer.py", "confirmation", "Stage 2: Confirmation Discovery"),
        ("main_baseline_analyzer.py", "baseline", "Stage 3: Baseline Discovery"),
        ("main_volume_analyzer.py", "volume", "Stage 4: Volume Discovery"),
    ]

    results = {"stages": {}, "success": True}

    for script, stage_name, description in stages:
        config_path = generate_config(stage_name, category, timeframe, symbols)
        success = run_stage(config_path, script, description)
        results["stages"][stage_name] = success

        if not success:
            logger.error(f"Pipeline failed at {description}")
            results["success"] = False
            break

    if results["success"]:
        logger.info(f"✅ 4-Stage Discovery Complete for {category}/{timeframe}")

    return results


def convert_to_strategy_factory(category: str, timeframe: str) -> bool:
    """Convert discovery results to Strategy Factory format."""
    logger.info(f"\nConverting to Strategy Factory format...")

    input_file = PROJECT_ROOT / "DiscoveryEngine" / "database" / f"volume_analysis_{category}_{timeframe}.json"

    if not input_file.exists():
        logger.error(f"No discovery results found: {input_file}")
        return False

    output_file = PROJECT_ROOT / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "execution/convert_discovery_to_strategies.py",
        "--timeframe", timeframe,
        "--source", "stage4",
        "--input", str(input_file),
        "--output", str(output_file)
    ]

    try:
        env = get_subprocess_env()
        subprocess.run(cmd, check=True, cwd=PROJECT_ROOT, capture_output=True, text=True, env=env)
        logger.info(f"✅ Converted to Strategy Factory format")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Conversion failed")
        return False


def run_strategy_factory(category: str, timeframe: str) -> bool:
    """Run Strategy Factory batch backtest."""
    logger.info(f"\nRunning Strategy Factory backtest...")

    candidates_file = PROJECT_ROOT / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"

    if not candidates_file.exists():
        logger.error(f"No candidates file found")
        return False

    output_file = PROJECT_ROOT / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"
    cmd = [
        sys.executable,
        "StrategyFactory/run_batch_backtest.py",
        "--timeframe", timeframe,
        "--candidates", str(candidates_file),
        "--output", str(output_file)
    ]

    try:
        env = get_subprocess_env()
        subprocess.run(cmd, check=True, cwd=PROJECT_ROOT, capture_output=True, text=True, env=env)
        logger.info(f"✅ Strategy Factory backtest complete")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Backtest failed")
        logger.error(f"STDERR: {e.stderr}")
        logger.error(f"STDOUT: {e.stdout}")
        return False


def load_json(filepath: Path) -> Optional[dict]:
    """Load JSON data safely."""
    if not filepath.exists():
        return None
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception:
        return None


def print_metrics_summary(category: str, timeframe: str):
    """Print metrics summary from discovery results."""

    # Load discovery results
    discovery_file = PROJECT_ROOT / "DiscoveryEngine" / "database" / f"volume_analysis_{category}_{timeframe}.json"
    backtest_file = PROJECT_ROOT / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"

    discovery_data = load_json(discovery_file)
    backtest_data = load_json(backtest_file)

    print("\n" + "="*60)
    print(f"METRICS SUMMARY: {category.upper()} {timeframe}")
    print("="*60)

    # Discovery metrics
    print("\n[Discovery Results]")
    if discovery_data:
        strategies = discovery_data if isinstance(discovery_data, list) else discovery_data.get('strategies', [])

        if strategies:
            pd = _get_pandas()
            if not pd:
                print("  pandas not available - showing summary without detailed metrics")
                print(f"  Total candidates: {len(strategies)}")
                return

            df = pd.DataFrame(strategies)

            # Flatten score dict if present
            if 'score' in df.columns and any(isinstance(x, dict) for x in df['score'] if x is not None):
                df_scores = pd.json_normalize(df['score'])
                df = pd.concat([df.drop(columns=['score']), df_scores], axis=1)

            total = len(df)

            # Map columns
            wr_col = 'win_rate' if 'win_rate' in df.columns else 'discovery_win_rate'
            pf_col = 'profit_factor' if 'profit_factor' in df.columns else 'discovery_pf'
            tr_col = 'signal_count' if 'signal_count' in df.columns else 'discovery_trades'
            sc_col = 'average_score' if 'average_score' in df.columns else 'discovery_score'

            avg_wr = df[wr_col].mean() if wr_col in df.columns else 0
            avg_pf = df[pf_col].mean() if pf_col in df.columns else 0
            avg_tr = df[tr_col].mean() if tr_col in df.columns else 0
            profitable = len(df[df[pf_col] > 1.0]) if pf_col in df.columns else 0

            print(f"  Total Candidates:     {total}")
            print(f"  Profitable (PF>1):    {profitable}")
            print(f"  Avg Win Rate:         {avg_wr:.1%}")
            print(f"  Avg Profit Factor:    {avg_pf:.2f}")
            print(f"  Avg Trade Count:      {avg_tr:.0f}")

            # Per-symbol summary
            if 'symbol' in df.columns and len(df['symbol'].unique()) > 0:
                print(f"\n  {'Symbol':<15} | {'Trades':<8} | {'Win Rate':<10} | {'PF':<8}")
                print(f"  {'-'*15}-|-{'-'*8}-|-{'-'*10}-|-{'-'*8}")

                for sym in df['symbol'].unique():
                    sym_df = df[df['symbol'] == sym]
                    if len(sym_df) > 0:
                        best = sym_df.sort_values(pf_col, ascending=False).iloc[0] if pf_col in sym_df.columns else sym_df.iloc[0]
                        trades = f"{best[tr_col]:.0f}" if tr_col in best and not pd.isna(best[tr_col]) else "N/A"
                        wr = f"{best[wr_col]:.1%}" if wr_col in best and not pd.isna(best[wr_col]) else "N/A"
                        pf = f"{best[pf_col]:.2f}" if pf_col in best and not pd.isna(best[pf_col]) else "N/A"
                        print(f"  {sym:<15} | {trades:<8} | {wr:<10} | {pf:<8}")
        else:
            print("  No candidates found")
    else:
        print("  Discovery results not found")

    # Backtest metrics
    print("\n[Backtest Results]")
    if backtest_data:
        results = backtest_data if isinstance(backtest_data, list) else backtest_data.get('results', [])

        if results:
            pd = _get_pandas()
            if not pd:
                print("  pandas not available - showing summary without detailed metrics")
                print(f"  Strategies tested: {len(results)}")
                return

            df = pd.DataFrame(results)
            total = len(df)
            passed = len(df[df['status'] == 'passed']) if 'status' in df.columns else total

            print(f"  Strategies Tested:    {total}")
            print(f"  Strategies Passed:    {passed}")

            if 'sharpe_ratio' in df.columns:
                print(f"  Avg Sharpe Ratio:     {df['sharpe_ratio'].mean():.2f}")
            if 'max_drawdown' in df.columns:
                print(f"  Avg Max Drawdown:     {df['max_drawdown'].mean():.1%}")
            if 'bars' in df.columns:
                print(f"  Avg Bars Tested:      {df['bars'].mean():.0f}")
        elif isinstance(backtest_data, dict) and 'total_strategies' in backtest_data:
            print(f"  Strategies Tested:    {backtest_data.get('total_strategies', 0)}")
            print(f"  Strategies Passed:    {backtest_data.get('strategies_passed', 0)}")
        else:
            print("  No backtest results")
    else:
        print("  Backtest not run (use --run-backtest)")

    print("\n[Output Files]")
    print(f"  Discovery: {discovery_file.relative_to(PROJECT_ROOT)}")
    if backtest_data:
        print(f"  Backtest:  {backtest_file.relative_to(PROJECT_ROOT)}")

    print("="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description='Unified Discovery Pipeline - Single entry point for all NNFX discovery',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python execution/run_discovery.py --category crypto
  python execution/run_discovery.py --category crypto --timeframe H1
  python execution/run_discovery.py --category commodities --run-backtest
  python execution/run_discovery.py --symbol EURUSD.sim --timeframe H4

Categories: crypto, commodities, indices, spot_fx_tier1, spot_fx_tier2, spot_fx_tier3, spot_fx_tier4
"""
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--category', type=str,
                       choices=['test', 'crypto', 'commodities', 'indices',
                                'spot_fx_tier1', 'spot_fx_tier2',
                                'spot_fx_tier3', 'spot_fx_tier4'],
                       help='Asset category to discover')
    group.add_argument('--symbol', type=str,
                       help='Single symbol override (e.g., EURUSD.sim)')

    parser.add_argument('--timeframe', type=str, default=None,
                        choices=['H1', 'H4', 'D1'],
                        help='Specific timeframe (default: all)')
    parser.add_argument('--run-backtest', action='store_true',
                        help='Run Strategy Factory backtest after discovery')
    parser.add_argument('--dry-run', action='store_true',
                        help='Dry run: generate configs and show symbols without running discovery')
    parser.add_argument('--skip-health-check', action='store_true',
                        help='Skip MT5 connectivity check (NOT recommended)')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Verbose logging')

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Determine category and symbols
    if args.symbol:
        category = "custom"
        symbols = [args.symbol]
    else:
        category = args.category
        symbols = None

    timeframes = [args.timeframe] if args.timeframe else ['H1', 'H4', 'D1']

    # Header
    logger.info(f"\n{'#'*60}")
    logger.info(f"UNIFIED DISCOVERY PIPELINE")
    logger.info(f"Category: {category.upper()}")
    logger.info(f"Timeframes: {', '.join(timeframes)}")
    if args.dry_run:
        logger.info(f"MODE: DRY RUN (config generation only)")
    logger.info(f"{'#'*60}\n")

    # Dry-run mode: generate configs and show symbols without running discovery
    if args.dry_run:
        logger.info("Dry run mode - generating configs and showing canonical symbols...")
        logger.info("")

        for tf in timeframes:
            logger.info(f"\nTimeframe: {tf}")
            logger.info(f"{'-'*60}")

            # Generate configs for all stages
            stages = [
                ("trigger", "Stage 1: Trigger Discovery"),
                ("confirmation", "Stage 2: Confirmation Discovery"),
                ("baseline", "Stage 3: Baseline Discovery"),
                ("volume", "Stage 4: Volume Discovery"),
            ]

            for stage, description in stages:
                config_path = generate_config(stage, category, tf, symbols, normalize_symbols=True)

                # Load and display config
                try:
                    with open(config_path, 'r') as f:
                        config = json.load(f)

                    symbols_in_config = config.get('symbol_settings', {}).get('symbols', [])
                    logger.info(f"  {description}")
                    logger.info(f"    Config: {config_path}")
                    logger.info(f"    Canonical symbols: {symbols_in_config}")
                except Exception as e:
                    logger.error(f"    Error reading config: {e}")

        logger.info(f"\n{'#'*60}")
        logger.info("DRY RUN COMPLETE")
        logger.info(f"{'#'*60}\n")
        sys.exit(0)

    # Health check
    if not args.skip_health_check:
        logger.info("Running health check...")
        health_check = _get_health_check()
        if not health_check:
            logger.warning("Health check skipped - module not available")
        elif not health_check.check_connectivity():
            logger.error("❌ Health Check Failed: MT5 connectivity issue.")
            sys.exit(1)

        suffix = get_symbol_suffix()
        test_symbol = f"EURUSD{suffix}" if suffix else "EURUSD"

        if health_check and not health_check.check_data_flow(test_symbol):
            logger.error("❌ Health Check Failed: Data flow verification failed.")
            sys.exit(1)

    start_time = datetime.now()
    all_results = {}

    for tf in timeframes:
        # Run 4-stage discovery
        result = run_4stage_pipeline(category, tf, symbols)

        if result["success"] and args.run_backtest:
            # Convert and backtest
            if convert_to_strategy_factory(category, tf):
                run_strategy_factory(category, tf)

        # Print metrics for this timeframe
        print_metrics_summary(category, tf)

        all_results[tf] = "✅ Complete" if result["success"] else "❌ Failed"

    # Final summary
    elapsed = datetime.now() - start_time
    logger.info(f"\n{'#'*60}")
    logger.info(f"FINAL SUMMARY")
    logger.info(f"{'#'*60}")
    for tf, status in all_results.items():
        logger.info(f"  {tf}: {status}")
    logger.info(f"Total time: {elapsed}")
    logger.info(f"{'#'*60}\n")


if __name__ == "__main__":
    main()
