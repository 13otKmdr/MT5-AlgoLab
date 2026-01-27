"""
FTMO Category Discovery Pipeline
Run discovery for a specific asset category across all timeframes.

Usage:
    # Run Crypto category (H1, H4, D1)
    python execution/run_ftmo_category_discovery.py --category crypto
    
    # Run specific timeframe only
    python execution/run_ftmo_category_discovery.py --category crypto --timeframe H1
    
Categories: crypto, commodities, indices, spot_fx_tier1, spot_fx_tier2, spot_fx_tier3, spot_fx_tier4
"""
import subprocess
import sys
import argparse
import logging
import json
from pathlib import Path
from datetime import datetime

logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("FTMOCategoryDiscovery")

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))
sys.path.insert(0, str(project_root / "execution"))
from DiscoveryEngine import health_check



def run_discovery_stage(config_name: str, stage_script: str, description: str) -> bool:
    """Run a single discovery stage"""
    logger.info(f"  Running: {description}")
    
    cmd = f"python DiscoveryEngine/{stage_script} --config {config_name}"
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            cwd=project_root
        )
        logger.info(f"  ✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"  ❌ {description} failed: {e.returncode}")
        return False


import deep_discovery_utils

def run_4stage_pipeline(category: str, timeframe: str, bars_discovery: int = 500) -> bool:
    """Run complete 4-stage NNFX pipeline for category/timeframe with Deep Discovery"""
    
    logger.info(f"\n{'='*60}")
    logger.info(f"CATEGORY: {category.upper()} | TIMEFRAME: {timeframe} | MODE: DEEP DISCOVERY")
    logger.info(f"DATA DEPTH: {bars_discovery} bars")
    logger.info(f"{'='*60}")
    
    # Stage definitions
    stages = [
        ("main_trigger_analyzer.py", "trigger", "Stage 1: Trigger Discovery"),
        ("main_confirmation_analyzer.py", "confirmation", "Stage 2: Confirmation Discovery"),
        ("main_baseline_analyzer.py", "baseline", "Stage 3: Baseline Discovery"),
        ("main_volume_analyzer.py", "volume", "Stage 4: Volume Discovery"),
    ]
    
    for script, stage_name, description in stages:
        # Generate DEEP config dynamically
        config_path = deep_discovery_utils.generate_deep_config(
            stage=stage_name,
            category=category,
            timeframe=timeframe,
            data_count=bars_discovery
        )
        
        # We pass the Absolute Path to the generated config
        # The run_discovery_stage function expects just the config filename IF it's in config/ dir,
        # OR a full path. We should check how run_discovery_stage works.
        # It calls: python DiscoveryEngine/{stage_script} --config {config_name}
        
        success = run_discovery_stage(config_path, script, description)
        if not success:
            logger.error(f"Pipeline failed at {description}")
            return False
    
    logger.info(f"✅ 4-Stage Deep Discovery Pipeline Complete for {category}/{timeframe}")
    return True


def convert_to_strategy_factory(category: str, timeframe: str) -> bool:
    """Convert discovery results to Strategy Factory format"""
    logger.info(f"\nConverting {category}/{timeframe} to Strategy Factory format...")
    
    # Look for category-specific output file
    input_file = project_root / "DiscoveryEngine" / "database" / f"volume_analysis_{category}_{timeframe}.json"
    
    if not input_file.exists():
        logger.error(f"No discovery results found: {input_file}")
        return False
    
    output_file = project_root / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Use stage4 source since we have volume_analysis output
    cmd = f"python execution/convert_discovery_to_strategies.py --timeframe {timeframe} --source stage4 --input {input_file} --output {output_file}"
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            cwd=project_root,
            capture_output=True,
            text=True
        )
        logger.info(f"✅ Converted to Strategy Factory format")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Conversion failed: {e.stderr[:500] if e.stderr else 'No error output'}")
        return False


def run_strategy_factory(category: str, timeframe: str) -> bool:
    """Run Strategy Factory batch backtest"""
    logger.info(f"\nRunning Strategy Factory backtest for {category}/{timeframe}...")
    
    candidates_file = project_root / "StrategyFactory" / "candidates" / f"discovery_candidates_{category}_{timeframe}.json"
    
    if not candidates_file.exists():
        # Try generic timeframe file
        candidates_file = project_root / "StrategyFactory" / "candidates" / f"discovery_candidates_{timeframe}.json"
    
    if not candidates_file.exists():
        logger.error(f"No candidates file found for {category}/{timeframe}")
        return False
    
    output_file = project_root / "StrategyFactory" / "reports" / f"backtest_results_{category}_{timeframe}.json"
    cmd = f"python StrategyFactory/run_batch_backtest.py --timeframe {timeframe} --candidates {candidates_file} --output {output_file}"
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            cwd=project_root,
            capture_output=True,
            text=True
        )
        logger.info(f"✅ Strategy Factory backtest complete")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Backtest failed: {e.stderr[:500] if e.stderr else 'No error output'}")
        return False


def run_portfolio_generator(category: str, timeframe: str) -> bool:
    """Generate final portfolio JSON from backtest results"""
    logger.info(f"\nGenerating Portfolio for {category}/{timeframe}...")
    
    cmd = f"python execution/generate_category_portfolio.py --category {category} --timeframe {timeframe}"
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            cwd=project_root,
            capture_output=True,
            text=True
        )
        logger.info(f"✅ Portfolio generation complete")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Portfolio generation failed: {e.stderr[:500] if e.stderr else 'No error output'}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Run FTMO Category Discovery Pipeline')
    parser.add_argument('--category', type=str, required=True,
                        choices=['test', 'crypto', 'commodities', 'indices',
                                 'spot_fx_tier1', 'spot_fx_tier2',
                                 'spot_fx_tier3', 'spot_fx_tier4'],
                        help='Asset category to run')
    parser.add_argument('--timeframe', type=str, default=None,
                        choices=['H1', 'H4', 'D1'],
                        help='Specific timeframe (default: all)')
    parser.add_argument('--skip-factory', action='store_true',
                        help='Skip Strategy Factory step')
    parser.add_argument('--skip-health-check', action='store_true',
                        help='Skip pre-run health check (NOT RECOMMENDED)')
    parser.add_argument('--bars-discovery', type=int, default=5000,
                        help='Number of bars to use for Discovery screening (default: 5000)')
    args = parser.parse_args()
    
    timeframes = [args.timeframe] if args.timeframe else ['H1', 'H4', 'D1']
    
    logger.info(f"\n{'#'*60}")
    logger.info(f"FTMO CATEGORY DISCOVERY: {args.category.upper()}")
    logger.info(f"Timeframes: {', '.join(timeframes)}")
    logger.info(f"{'#'*60}\n")
    
    # Enforce Health Check
    if not args.skip_health_check:
        logger.info("Running system health check...")
        if not health_check.check_connectivity():
            logger.error("❌ Health Check Failed: MT5 connectivity issue.")
            logger.error("Aborting discovery to prevent invalid results.")
            sys.exit(1)
        
        # Load suffix from env_config
        suffix = ""
        try:
            env_config_path = project_root / "execution" / "env_config.json"
            if env_config_path.exists():
                with open(env_config_path, 'r') as f:
                    cfg = json.load(f)
                    curr = cfg.get("current_environment", "local")
                    suffix = cfg.get("environments", {}).get(curr, {}).get("symbol_suffix", "")
        except Exception as e:
            logger.warning(f"Could not load environment suffix: {e}")

        test_symbol = f"EURUSD{suffix}"
        
        # Check data flow on a representative symbol
        if not health_check.check_data_flow(test_symbol): 
             logger.warning(f"⚠️ Health Check Warning: Data flow check failed on {test_symbol}")
             logger.error("❌ Health Check Failed: Data flow verification failed.")
             sys.exit(1)
             
    start_time = datetime.now()
    results = {}
    
    for tf in timeframes:
        # Step 1: Run 4-stage discovery
        discovery_ok = run_4stage_pipeline(args.category, tf, bars_discovery=args.bars_discovery)
        
        if discovery_ok and not args.skip_factory:
            # Step 2: Convert to Strategy Factory
            convert_ok = convert_to_strategy_factory(args.category, tf)
            
            if convert_ok:
                # Step 3: Run Strategy Factory
                factory_ok = run_strategy_factory(args.category, tf)
                
                if factory_ok:
                    # Step 4: Generate Portfolio
                    portfolio_ok = run_portfolio_generator(args.category, tf)
                    results[tf] = "✅ Complete (Portfolio Ready)" if portfolio_ok else "⚠️ Portfolio Failed"
                else:
                    results[tf] = "⚠️ Factory Failed"
            else:
                results[tf] = "⚠️ Conversion Failed"
        elif discovery_ok:
            results[tf] = "✅ Discovery Complete (Factory Skipped)"
        else:
            results[tf] = "❌ Discovery Failed"
    
    # Summary
    elapsed = datetime.now() - start_time
    logger.info(f"\n{'#'*60}")
    logger.info(f"SUMMARY: {args.category.upper()}")
    logger.info(f"{'#'*60}")
    for tf, status in results.items():
        logger.info(f"  {tf}: {status}")
    logger.info(f"Total time: {elapsed}")
    logger.info(f"{'#'*60}\n")


if __name__ == "__main__":
    main()
