"""
Production Live Runner
Entry point for multi-asset strategy execution with compliance guardrails.
"""
import sys
from pathlib import Path
import logging
import MetaTrader5 as mt5

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from live.master_controller import MasterController

# Logging Config
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("live/production_log.txt"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def main():
    logger.info("="*80)
    logger.info("   PRODUCTION TRADING STARTED   ")
    logger.info("="*80)

    # 1. Initialize MT5
    if not mt5.initialize():
        logger.error("MT5 Initialization failed.")
        return

    # 2. Define Portfolios
    # This would ideally come from a JSON config
    portfolio_config = [
        {
            "symbol": "USDJPY",
            "timeframe": "H1",
            "trigger": {"period": 14},
            "confirmation": {"period": 14},
            "baseline": {"period": 200},
            "exit": {"multiplier": 2.0}
        },
        {
            "symbol": "EURJPY",
            "timeframe": "H1",
            "trigger": {"period": 14},
            "confirmation": {"period": 14},
            "baseline": {"period": 200},
            "exit": {"multiplier": 2.0}
        }
    ]

    # 3. Start Controller
    try:
        controller = MasterController(portfolio_config)
        controller.start(interval_seconds=300) # Poll every 5 minutes
    except Exception as e:
        logger.critical(f"Fatal Error in Master Loop: {e}")
    finally:
        mt5.shutdown()
        logger.info("Shutdown complete.")

if __name__ == "__main__":
    main()
