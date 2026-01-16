"""
Stress Test Runner
Validates a strategy across a wide range of symbols and timeframes
to ensure robustness and identify "Product Market Fit".
"""
import sys
import json
import logging
import argparse
from pathlib import Path
from datetime import datetime

# Add parent directories to path
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "DiscoveryEngine"))

from bridge.mt5_client import MT5Client
from strategies.trix_aroon_ema import TrixAroonEmaStrategy
from backtesting.engine import BacktestEngine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

STRESS_SYMBOLS = [
    "EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", # Majors
    "EURJPY", "GBPJPY", "AUDJPY", # Crosses
    "XAUUSD", "BTCUSD" # Commodities/Crypto
]

def run_stress_test(config_path: str):
    logger.info("="*80)
    logger.info("STRATEGY STRESS TEST")
    logger.info("="*80)
    
    with open(config_path, 'r') as f:
        config = json.load(f)
        
    s_conf = config.get('strategy', config) # Handle different config structures
    
    # Extract params
    params = {
        "trix": s_conf['trigger']['period'],
        "aroon": s_conf['confirmation']['period'],
        "ema": s_conf['baseline']['period'],
        "atr_mult": s_conf['exit']['multiplier']
    }
    
    logger.info(f"Testing Strategy: {s_conf.get('name', 'Unknown')}")
    logger.info(f"Params: {params}")
    
    client = MT5Client()
    if not client.connect():
        logger.error("MT5 Connection Failed")
        return
        
    results = []
    
    try:
        strategy = TrixAroonEmaStrategy(
            trix_period=params['trix'],
            aroon_period=params['aroon'],
            atr_period=14,
            ema_period=params['ema'],
            atr_multiplier=params['atr_mult'],
            max_hold_candles=20
        )
        
        for symbol in STRESS_SYMBOLS:
            logger.info(f"Testing {symbol}...")
            data = client.get_price_data(symbol, "H1", count=2000)
            
            if data is None or len(data) < 500:
                logger.warning(f"Skipping {symbol} (No Data)")
                continue
                
            engine = BacktestEngine(strategy, initial_balance=10000)
            res = engine.run(data)
            m = res['metrics']
            
            results.append({
                "symbol": symbol,
                "win_rate": m['win_rate'],
                "profit": m['total_profit'],
                "sharpe": m['sharpe_ratio'],
                "drawdown": m['max_drawdown_pct']
            })
            
            status = "✅" if m['total_profit'] > 0 else "❌"
            logger.info(f"  {status} Profit: ${m['total_profit']:.2f} | WR: {m['win_rate']:.1%} | Sharpe: {m['sharpe_ratio']:.2f}")
            
    finally:
        client.disconnect()
        
    # Summary
    print("\n" + "="*80)
    print(f"{'SYMBOL':<10} | {'PROFIT':<10} | {'WR':<8} | {'SHARPE':<8} | {'DD':<8}")
    print("-" * 60)
    for r in results:
        print(f"{r['symbol']:<10} | ${r['profit']:<9.2f} | {r['win_rate']:<7.1%} | {r['sharpe']:<8.2f} | {r['drawdown']:<7.1f}%")
    print("="*80)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="StrategyFactory/config/usdjpy_prototype.json")
    args = parser.parse_args()
    
    run_stress_test(args.config)
