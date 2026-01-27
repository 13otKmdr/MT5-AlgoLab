"""
Sequence Orchestrator
Run multiple FTMO category discovery pipelines sequentially.

Usage:
    python execution/run_category_sequence.py --categories spot_fx_tier1 spot_fx_tier2
"""
import argparse
import subprocess
import sys
import logging
from pathlib import Path
from datetime import datetime
import time

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("execution/sequence_orchestrator.log")
    ]
)
logger = logging.getLogger("SequenceOrchestrator")

def run_category(category):
    logger.info(f"\n{'='*50}")
    logger.info(f"STARTING CATEGORY: {category}")
    logger.info(f"{'='*50}")
    
    # Construct command. Note: We do NOT skip factory, as requested.
    cmd = [
        sys.executable, 
        "execution/run_ftmo_category_discovery.py",
        "--category", category,
        "--skip-health-check" # Skip health check for subsequent runs to save time, or keep it? 
        # Better to keep it or maybe pass it? run_ftmo_category_discovery checks it once per run.
    ]
    
    start_time = time.time()
    try:
        # Run the discovery script
        # We stream output to stdout so it's visible in the main log
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        
        # Read output line by line
        for line in process.stdout:
            print(line, end='')
            
        process.wait()
        
        duration = time.time() - start_time
        
        if process.returncode == 0:
            logger.info(f"✅ {category} completed successfully in {duration:.1f}s")
            return True
        else:
            logger.error(f"❌ {category} failed with exit code {process.returncode}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Exception running {category}: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Run sequence of discovery categories")
    parser.add_argument('--categories', nargs='+', required=True, help="List of categories to run")
    args = parser.parse_args()
    
    logger.info("Starting Sequence Orchestrator")
    logger.info(f"Categories to run: {args.categories}")
    
    results = {}
    
    for category in args.categories:
        success = run_category(category)
        results[category] = "✅ Success" if success else "❌ Failed"
        
        # Add a small delay between runs to let MT5 stabilize
        time.sleep(5)
        
    logger.info("\n" + "="*50)
    logger.info("SEQUENCE SUMMARY")
    logger.info("="*50)
    for cat, res in results.items():
        logger.info(f"{cat}: {res}")
        
if __name__ == "__main__":
    main()
