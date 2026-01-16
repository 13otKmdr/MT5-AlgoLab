"""
NNFX Discovery Engine Runner
Orchestrates the testing of 5-component strategies
"""
import json
import logging
import itertools
from pathlib import Path
from typing import Dict, List
import pandas as pd
import numpy as np

# Imports (assuming path setup in calling script or installed package)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from bridge.mt5_client import MT5Client
from logic.nnfx_validation import NNFXValidator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NNFXDiscoveryEngine:
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "nnfx_strategies.json")
        self.config = self._load_config(config_path)
        self.client = MT5Client()
        self.validator = NNFXValidator()
        
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            return json.load(f)

    def run(self):
        logger.info("Starting NNFX Discovery Engine...")
        
        if not self.client.connect():
            logger.error("Failed to connect to MT5")
            return

        try:
            settings = self.config['symbol_settings']
            symbols = settings['symbols']
            timeframes = settings['timeframe']
            if isinstance(timeframes, str):
                timeframes = [timeframes]
                
            count = settings['data_count']
            
            # Cartesian Product of Components
            comps = self.config['components']
            combos = list(itertools.product(
                comps['triggers'],
                comps['confirmations'],
                comps['baselines'],
                comps['volumes'],
                comps['exits']
            ))
            
            logger.info(f"Generated {len(combos)} strategy combinations to test per symbol/timeframe.")
            
            for symbol in symbols:
                for tf in timeframes:
                    logger.info(f"--- Scanning {symbol} on {tf} ---")
                    self._process_symbol(symbol, tf, count, combos)
                
        finally:
            self.client.disconnect()

    def _process_symbol(self, symbol, timeframe, count, combos):
        logger.info(f"Processing {symbol}...")
        
        # 1. Fetch Price Data (OHLC + ATR)
        price_data = self.client.get_price_data(symbol, timeframe, count)
        if price_data is None: 
            return

        # Calculate ATR (if not from MT5, do it here. MT5 client returns OHLC)
        # We need ATR for risk. Let's assume we fetch it or calc it.
        # For efficiency, let's calculate ATR in python
        price_data['atr'] = self._calculate_atr(price_data, 14)

        # 2. Iterate Combos
        for trigger, confirm, base, vol, exit_ind in combos:
            
            # Fetch Indicators (Cached ideally)
            # In a real engine, we'd cache these buffers so we don't fetch TRIX(14) 100 times.
            # implementing simple fetch for now.
            
            # Fetch components...
            components_data = {
                'trigger': self._get_indicator(symbol, timeframe, trigger, count),
                'confirm': self._get_indicator(symbol, timeframe, confirm, count),
                'baseline': self._get_indicator(symbol, timeframe, base, count),
                'volume': self._get_indicator(symbol, timeframe, vol, count),
                'exit': self._get_indicator(symbol, timeframe, exit_ind, count)
            }
            
            # Check if any data missing and log which one
            missing = [k for k, v in components_data.items() if v is None]
            if missing:
                logger.warning(f"  Missing components for combo: {missing}")
                continue
                
            data_dict = {
                'close': price_data['close'].values,
                'high': price_data['high'].values,
                'low': price_data['low'].values,
                'atr': price_data['atr'].values,
                'time': price_data['time'].values
            }
            data_dict.update(components_data)
                
            # Align (Pandas)
            df = self.validator.align_data(data_dict)
            logger.info(f"  Data aligned: {len(df)} rows remain after dropna.")
            
            if len(df) < 50:
                logger.warning("  Too few rows for reliable test. Skipping.")
                continue

            # Generate Signals
            signals = self.validator.generate_signals(df, {})
            sig_count = np.count_nonzero(signals)
            logger.info(f"  Signals generated: {sig_count} entries found.")
            
            # Simulate
            trades = self.validator.simulate_trades(
                df, 
                signals, 
                atr_multiplier_sl=1.5,
                atr_multiplier_tp1=1.0
            )
            
            metrics = self.validator.calculate_interleaved_metrics(trades)
            
            # Robustness Filter
            # 1. High Score (> 50%)
            # 2. Passed Robustness Check (IS/OOS Variance < 20%)
            
            is_m = metrics['is_metrics']
            oos_m = metrics['oos_metrics']
            
            score = metrics['robustness_score']
            variation = metrics['variation_pct']
            passed = metrics['passed']
            
            if passed: # Strict Pass
                logger.info(f"  FOUND ROBUST: {trigger['name']}/{confirm['name']}")
                logger.info(f"    In-Sample: WR {is_m['win_rate']:.1%} | Profit {is_m['total_profit']:.1f}")
                logger.info(f"    Out-Sample: WR {oos_m['win_rate']:.1%} | Profit {oos_m['total_profit']:.1f}")
                logger.info(f"    Robustness: {score:.2f} (Var: {variation:.1%})")

    def _get_indicator(self, symbol, time, conf, count):
        # Wrapper to fetch from MT5
        # Handles named indicators
        # TODO: Implement robust mapping or direct call
        # For now, stubbing with 'close' to prevent crash if not implemented in MT5 Client
        # Real implementation needs map_indicator_name in MT5Client
        return self.client.get_indicator_data(symbol, time, conf['name'], conf.get('params', {}), count)

    def _calculate_atr(self, df, period=14):
        high = df['high']
        low = df['low']
        close = df['close'].shift(1)
        tr = pd.concat([high-low, abs(high-close), abs(low-close)], axis=1).max(axis=1)
        return tr.rolling(period).mean()

if __name__ == "__main__":
    Runner = NNFXDiscoveryEngine()
    Runner.run()
