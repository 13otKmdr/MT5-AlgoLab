"""
Mass Discovery Runner with CLI Config Support
Supports parallel execution via --config flag
"""
import sys
import os
import argparse
from pathlib import Path
import logging

# Set up paths
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from DiscoveryEngine.main_nnfx import NNFXDiscoveryEngine

def setup_logging(timeframe: str):
    """Setup logging with timeframe-specific log file (unbuffered)"""
    # Log files go in DiscoveryEngine/logs/
    logs_dir = project_root / "DiscoveryEngine" / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"mass_discovery_{timeframe}.log"
    
    # Create unbuffered file handler for real-time log visibility
    file_handler = logging.FileHandler(log_file, mode='a')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    
    # Force flush after each log message
    class FlushHandler(logging.StreamHandler):
        def emit(self, record):
            super().emit(record)
            self.flush()
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[file_handler, FlushHandler()]
    )
    return logging.getLogger(f"MassDiscovery_{timeframe}")

def main():
    parser = argparse.ArgumentParser(description='Run Mass Discovery Scan')
    parser.add_argument('--config', type=str, default='mass_discovery',
                        help='Config name without .json (e.g., mass_discovery_H1)')
    args = parser.parse_args()
    
    # Determine timeframe from config name for logging
    if '_H1' in args.config:
        timeframe = 'H1'
    elif '_H4' in args.config:
        timeframe = 'H4'
    elif '_D1' in args.config:
        timeframe = 'D1'
    else:
        timeframe = 'ALL'
    
    logger = setup_logging(timeframe)
    logger.info(f"Initializing Mass Discovery Scan (Config: {args.config})...")
    
    config_path = project_root / "DiscoveryEngine" / "config" / f"{args.config}.json"
    
    if not config_path.exists():
        logger.error(f"Config file not found: {config_path}")
        return

    try:
        engine = NNFXDiscoveryEngine(config_path=str(config_path))
        logger.info(f"Discovery Engine loaded. Starting {timeframe} scan...")
        engine.run()
        logger.info(f"Mass Discovery Scan ({timeframe}) completed successfully.")
    except Exception as e:
        logger.error(f"Scan failed with error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        sys.exit(1)

if __name__ == "__main__":
    main()
