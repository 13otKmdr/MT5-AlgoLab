"""
Automated Discovery-to-Strategy Pipeline
Chains Discovery -> Portfolio Generation -> Strategy Factory for a specific timeframe.
"""
import subprocess
import sys
import argparse
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PipelineRunner")

project_root = Path(__file__).parent.parent

def run_command(command, description):
    logger.info(f"\n--- Starting: {description} ---")
    logger.info(f"Command: {command}")
    
    try:
        # Run command and wait for completion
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
    parser = argparse.ArgumentParser(description='Run Automated Discovery Pipeline')
    parser.add_argument('--timeframe', type=str, required=True, help='Timeframe (H1, H4, D1)')
    args = parser.parse_args()
    
    tf = args.timeframe
    
    # Step 1: Run Discovery Engine
    discovery_cmd = f"python execution/run_mass_discovery.py --config mass_discovery_{tf}"
    if not run_command(discovery_cmd, f"Discovery Scan ({tf})"):
        return

    # Step 2: Generate Portfolio Config
    gen_cmd = f"python execution/generate_portfolios.py --timeframe {tf}"
    if not run_command(gen_cmd, f"Portfolio Generation ({tf})"):
        return
        
    # Step 3: Run Strategy Factory (Backtest/Verification)
    strat_cmd = f"python execution/run_portfolio_parallel.py --timeframe {tf}"
    if not run_command(strat_cmd, f"Strategy Factory Execution ({tf})"):
        return
        
    logger.info("="*60)
    logger.info(f"PIPELINE COMPLETE for {tf}")
    logger.info(f"Result: StrategyFactory/reports/portfolio_report_{tf}.md")
    logger.info("="*60)

if __name__ == "__main__":
    main()
