"""
USDJPY Prototype Launcher
Executes the validated USDJPY strategy logic.
Currently configured for SIMULATION/BACKTEST verification.
"""
import sys
import json
import logging
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_prototype():
    logger.info("="*80)
    logger.info("USDJPY PROTOTYPE - STRATEGY EXECUTION")
    logger.info("="*80)
    
    # Load Config
    config_path = Path(__file__).parent / "config/usdjpy_prototype.json"
    with open(config_path, 'r') as f:
        config = json.load(f)
        
    s_conf = config['strategy']
    logger.info(f"Loaded Strategy: {s_conf['name']}")
    logger.info(f"Parameters: TRIX={s_conf['trigger']['period']}, Aroon={s_conf['confirmation']['period']}, EMA={s_conf['baseline']['period']}")
    
    # Initialize Strategy
    strategy = TrixAroonEmaStrategy(
        trix_period=s_conf['trigger']['period'],
        aroon_period=s_conf['confirmation']['period'],
        atr_period=s_conf['exit']['period'],
        ema_period=s_conf['baseline']['period'],
        atr_multiplier=s_conf['exit']['multiplier'],
        max_hold_candles=s_conf['max_hold_candles']
    )
    
    # Connect to MT5
    client = MT5Client()
    if not client.connect():
        logger.error("Failed to connect to MT5")
        return

    try:
        # Get Data
        symbol = config['backtest']['symbol']
        timeframe = config['backtest']['timeframe']
        bars = config['backtest']['bars']
        
        logger.info(f"Fetching live data for {symbol} {timeframe}...")
        price_data = client.get_price_data(symbol, timeframe, count=bars)
        
        if price_data is None:
            logger.error("Failed to fetch data")
            return
            
        # Run Verification Backtest
        engine = BacktestEngine(strategy, initial_balance=config['backtest']['initial_balance'])
        res = engine.run(price_data)
        metrics = res['metrics']
        
        # Display Final Status
        logger.info("\nPrototype Status Report:")
        logger.info(f"Symbol: {symbol}")
        logger.info(f"Return: {metrics['return_pct']:.2f}%")
        logger.info(f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        logger.info(f"Max Drawdown: {metrics['max_drawdown_pct']:.2f}%")
        
        if metrics['sharpe_ratio'] > 2.0:
            logger.info("\n✅ STRATEGY HEALTHY - Ready for Deployment")
        else:
            logger.warning("\n⚠️ STRATEGY DEGRADED - Review before Deployment")
            
    finally:
        client.disconnect()

if __name__ == "__main__":
    run_prototype()
