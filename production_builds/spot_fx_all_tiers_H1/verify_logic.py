"""
Verification script for Bot Logic
"""
import json
import logging
import pandas as pd
import numpy as np
from lib.strategy import DynamicNNFXStrategy

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_strategy():
    # Load first strategy from config
    with open('config/strategies.json', 'r') as f:
        config = json.load(f)
    
    s_cfg = config['strategies'][0] # EURUSD with ALMA exit
    logger.info(f"Testing strategy for {s_cfg['symbol']}")
    
    strategy = DynamicNNFXStrategy(s_cfg)
    
    # Create fake data
    bars = 500
    data = pd.DataFrame({
        'open': np.random.randn(bars) + 1.1,
        'high': np.random.randn(bars) + 1.2,
        'low': np.random.randn(bars) + 1.0,
        'close': np.random.randn(bars) + 1.1,
        'tick_volume': np.random.randint(100, 1000, bars)
    })
    
    try:
        logger.info("Step 1: Calculating indicators...")
        strategy.calculate_indicators(data)
        logger.info("Indicator calculation SUCCESSFUL")
        
        # Verify ALMA mapping (exit)
        if strategy.exit_data is not None and not np.all(strategy.exit_data == 0):
            logger.info("ALMA exit data correctly calculated (non-zero)")
        else:
            logger.warning("ALMA exit data is zero or None - check mapping!")
            
        logger.info("Step 2: Checking entry signal...")
        signal = strategy.get_entry_signal(len(data) - 2)
        logger.info(f"Entry signal check complete. Result: {signal}")
        
        return True
    except Exception as e:
        logger.error(f"Verification failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    test_strategy()
