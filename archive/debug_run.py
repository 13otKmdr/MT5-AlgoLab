import sys
from pathlib import Path
import pandas as pd
import logging
import numpy as np

# Setup Path
sys.path.insert(0, str(Path(__file__).parent.parent)) # Root
sys.path.insert(0, str(Path(__file__).parent.parent / "DiscoveryEngine"))
sys.path.insert(0, str(Path(__file__).parent))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.engine import BacktestEngine
from DiscoveryEngine.indicators.library import IndicatorLibrary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DebugRun")

def main():
    client = MT5Client()
    if not client.connect():
        logger.error("MT5 Connection Failed")
        return

    symbol = "EURGBP"
    timeframe = "M15"
    count = 2000

    logger.info(f"Fetching {count} bars for {symbol} {timeframe}...")
    data = client.get_price_data(symbol, timeframe, count)
    
    if data is None or len(data) == 0:
        logger.error("No data received")
        return
        
    logger.info(f"Data received: {len(data)} rows")
    logger.info(f"First 5 Rows:\n{data.head()}")
    logger.info(f"Last 5 Rows:\n{data.tail()}")

    # Strategy
    strategy = TrixAroonEmaStrategy(
        trix_period=14,
        aroon_period=14,
        ema_period=200,
        atr_multiplier=1.5
    )

    logger.info("Initializing BacktestEngine...")
    engine = BacktestEngine(strategy)
    
    # Manual Indicator Check
    logger.info("Manually calculating indicators to verify...")
    high = data['high'].values
    low = data['low'].values
    close = data['close'].values
    
    trix = IndicatorLibrary.trix(close, 14)
    aroon = IndicatorLibrary.aroon(high, low, 14)
    ema = IndicatorLibrary.ema(close, 200)
    
    logger.info(f"TRIX sample (last 5): {trix[-5:]}")
    logger.info(f"Aroon sample (last 5): {aroon[-5:]}")
    logger.info(f"EMA sample (last 5): {ema[-5:]}")
    logger.info(f"Close sample (last 5): {close[-5:]}")

    # Check for NaNs
    if np.isnan(trix).all(): logger.error("TRIX is all NaN!")
    if np.isnan(aroon).all(): logger.error("Aroon is all NaN!")
    
    # Run Engine
    logger.info("Running Engine...")
    results = engine.run(data)
    
    m = results['metrics']
    logger.info("="*30)
    logger.info("METRICS")
    logger.info("="*30)
    logger.info(f"Total Trades: {m['total_trades']}")
    logger.info(f"Win Rate: {m['win_rate']:.2%}")
    logger.info(f"Total Profit: {m['total_profit']}")
    
    client.disconnect()

if __name__ == "__main__":
    main()
