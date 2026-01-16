"""
Production Launcher (Generated)
Build Timestamp: 2026-01-15 21:06:53.383666
"""
import sys
import json
import logging
import MetaTrader5 as mt5
from pathlib import Path

# Force local imports from this build directory
sys.path.insert(0, str(Path(__file__).parent))

from live.master_controller import MasterController

# Logging Setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("execution.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def main():
    logger.info("Initializing Production Build...")
    
    # Load Config
    try:
        with open("config.json", 'r') as f:
            config = json.load(f)
            # Normalize config to list if single object
            if isinstance(config, dict) and 'strategy' in config:
                 # Wrap single config in list for MasterController or extract pertinent list
                 # Assuming config file structure. For now, let's wrap logic.
                 # If config file is the standard strategy_config.json structure:
                 # We construct the master controller input manually or expect a list.
                 # Let's assume we pass the config directly if it's a list, or wrapped.
                 pass
    except Exception as e:
        logger.critical(f"Failed to load config: {e}")
        return

    # Initialize MT5
    if not mt5.initialize():
        logger.error("MT5 Initialization failed.")
        return

    try:
        # Check if config is a single strategy or list
        if isinstance(config, dict):
            # Adapt single config to MasterController expectation (List[Dict])
            # We map the standard strategy config keys to what MasterController needs
            # MasterController expects: symbol, timeframe, trigger, confirmation, baseline, exit
            # Our json usually has 'strategy': Ellipsis, 'backtest': Ellipsis
            
            s_conf = config.get('strategy', config)
            b_conf = config.get('backtest', {})
            
            # Merge minimal requirements
            strat_config = {
                "symbol": b_conf.get('symbol', "USDJPY"), # Default or from backtest section
                "timeframe": b_conf.get('timeframe', "H1"),
                "trigger": s_conf.get('trigger', {}),
                "confirmation": s_conf.get('confirmation', {}),
                "baseline": s_conf.get('baseline', {}),
                "exit": s_conf.get('exit', {})
            }
            portfolio = [strat_config]
        elif isinstance(config, list):
            portfolio = config
        else:
            logger.error("Invalid config format.")
            return

        logger.info(f"Starting Master Controller with {len(portfolio)} strategies.")
        controller = MasterController(portfolio)
        controller.start()
        
    except Exception as e:
        logger.critical(f"Runtime Error: {e}")
    finally:
        mt5.shutdown()

if __name__ == "__main__":
    main()
