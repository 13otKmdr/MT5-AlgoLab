import sys
import os
from pathlib import Path
import logging

# Set up paths
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from DiscoveryEngine.main_nnfx import NNFXDiscoveryEngine

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(project_root / "mass_discovery.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("MassDiscovery")

def main():
    logger.info("Initializing Mass Discovery Scan...")
    config_path = project_root / "DiscoveryEngine" / "config" / "mass_discovery.json"
    
    if not config_path.exists():
        logger.error(f"Config file not found: {config_path}")
        return

    try:
        engine = NNFXDiscoveryEngine(config_path=str(config_path))
        logger.info("Discovery Engine loaded. Starting scan...")
        engine.run()
        logger.info("Mass Discovery Scan completed successfully.")
    except Exception as e:
        logger.error(f"Scan failed with error: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    main()
