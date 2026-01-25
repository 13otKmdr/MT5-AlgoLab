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
import health_check



def run_discovery_stage(config_name: str, stage_script: str, description: str) -> bool:
    """Run a single discovery stage"""
    logger.info(f"  Running: {description}")
    
    cmd = f"python DiscoveryEngine/{stage_script} --config {config_name}"
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            check=True,
            cwd=project_root,
            capture_output=True,
            text=True
        )
        logger.info(f"  ✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"  ❌ {description} failed: {e.returncode}")
        logger.error(f"  Error: {e.stderr[:500] if e.stderr else 'No error output'}")
        return False


def run_4stage_pipeline(category: str, timeframe: str) -> bool:
    """Run complete 4-stage NNFX pipeline for category/timeframe"""
    
    logger.info(f"\n{'='*60}")
    logger.info(f"CATEGORY: {category.upper()} | TIMEFRAME: {timeframe}")
    logger.info(f"{'='*60}")
    
    # Stage configs are named: {stage}_analyzer_{category}_{timeframe}
    stages = [
        ("main_trigger_analyzer.py", f"trigger_analyzer_{category}_{timeframe}", "Stage 1: Trigger Discovery"),
        ("main_confirmation_analyzer.py", f"confirmation_analyzer_{category}_{timeframe}", "Stage 2: Confirmation Discovery"),
        ("main_baseline_analyzer.py", f"baseline_analyzer_{category}_{timeframe}", "Stage 3: Baseline Discovery"),
        ("main_volume_analyzer.py", f"volume_analyzer_{category}_{timeframe}", "Stage 4: Volume Discovery"),
    ]
    
    for script, config, description in stages:
        # Check config exists
        config_path = project_root / "DiscoveryEngine" / "config" / f"{config}.json"
        if not config_path.exists():
            logger.error(f"  Config not found: {config_path}")
            return False
        
        success = run_discovery_stage(config, script, description)
        if not success:
            logger.error(f"Pipeline failed at {description}")
            return False
    
    logger.info(f"✅ 4-Stage Pipeline Complete for {category}/{timeframe}")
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


def main():
    parser = argparse.ArgumentParser(description='Run FTMO Category Discovery Pipeline')
    parser.add_argument('--category', type=str, required=True,
                        choices=['crypto', 'commodities', 'indices', 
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
        
        # Check data flow on a representative symbol if possible, or just connectivity
        # We'll use a standard symbol for data check or skip if unsure
        if not health_check.check_data_flow("EURUSD.sim"): # Try with .sim first since we updated
             logger.warning("⚠️ Health Check Warning: Data flow check failed on EURUSD.sim")
             # We might want to be strict here too, but let's see
             # User said: "Next time if the health checks fail, don't continue."
             logger.error("❌ Health Check Failed: Data flow verification failed.")
             sys.exit(1)
             
    start_time = datetime.now()
    results = {}
    
    for tf in timeframes:
        # Step 1: Run 4-stage discovery
        discovery_ok = run_4stage_pipeline(args.category, tf)
        
        if discovery_ok and not args.skip_factory:
            # Step 2: Convert to Strategy Factory
            convert_ok = convert_to_strategy_factory(args.category, tf)
            
            if convert_ok:
                # Step 3: Run Strategy Factory
                factory_ok = run_strategy_factory(args.category, tf)
                results[tf] = "✅ Complete" if factory_ok else "⚠️ Factory Failed"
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
