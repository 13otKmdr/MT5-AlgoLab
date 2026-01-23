"""
Simplified Discovery Pipeline Runner
Uses the new Trigger/Exit only discovery engine for faster processing.
"""
import subprocess
import sys
import argparse
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("SimplifiedPipeline")

project_root = Path(__file__).parent.parent


def run_command(command, description):
    logger.info(f"\n--- Starting: {description} ---")
    logger.info(f"Command: {command}")
    
    try:
        process = subprocess.run(
            command,
            shell=True,
            check=True,
            cwd=project_root
        )
        logger.info(f"--- Completed: {description} ---\n")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"!!! Error in {description} (Exit Code: {e.returncode}) !!!")
        return False


def main():
    parser = argparse.ArgumentParser(description='Run Simplified Discovery Pipeline')
    parser.add_argument('--timeframe', type=str, required=True, help='Timeframe (H1, H4, D1)')
    args = parser.parse_args()
    
    tf = args.timeframe
    
    logger.info("=" * 60)
    logger.info(f"SIMPLIFIED DISCOVERY PIPELINE - {tf}")
    logger.info("Trigger/Exit only (289 combos vs 9,800)")
    logger.info("=" * 60)
    
    # Step 1: Run Trigger/Exit Discovery
    discovery_cmd = f"python DiscoveryEngine/main_trigger_exit.py --config trigger_exit_discovery_{tf}"
    if not run_command(discovery_cmd, f"Trigger/Exit Discovery ({tf})"):
        return
    
    # Step 2: Generate Portfolio (may need update for new format)
    # gen_cmd = f"python execution/generate_portfolios.py --timeframe {tf}"
    # if not run_command(gen_cmd, f"Portfolio Generation ({tf})"):
    #     return
    
    logger.info("=" * 60)
    logger.info(f"PIPELINE COMPLETE for {tf}")
    logger.info(f"Candidates: DiscoveryEngine/database/trigger_exit_candidates_{tf}.json")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
