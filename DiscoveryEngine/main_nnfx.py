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
        
        # Support custom output file for parallel runs
        output_filename = self.config.get('output_file', 'nnfx_candidates.json')
        self.candidates_path = Path(__file__).parent / "database" / output_filename
        self.candidates_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing candidates to enable resume
        if self.candidates_path.exists():
            with open(self.candidates_path, 'r') as f:
                try:
                    self.candidates = json.load(f)
                    logger.info(f"Loaded {len(self.candidates)} existing candidates.")
                except json.JSONDecodeError:
                    self.candidates = []
        else:
            self.candidates = []
        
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
                    # Resume Check
                    if self._is_processed(symbol, tf):
                        logger.info(f"Skipping {symbol} {tf} (Already Processed)")
                        continue

                    logger.info(f"--- Scanning {symbol} on {tf} ---")
                    self._process_symbol(symbol, tf, count, combos)
                
        finally:
            self.client.disconnect()

    def _is_processed(self, symbol, timeframe):
        """Check if we already have robust candidates for this pair"""
        # If we have ANY candidate for this sym/tf, assume scanned.
        # This prevents re-scanning. 
        # Ideally we'd have a separate 'completed_jobs' log, but this works for finding robust strats.
        # If a pair had 0 robust strats, this logic would re-scan it. That's acceptable (retry).
        for c in self.candidates:
            if c['symbol'] == symbol and c['timeframe'] == timeframe:
                return True
        return False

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
                'trigger': self._normalize_signal(
                    self._get_indicator(symbol, timeframe, trigger, count),
                    trigger
                ),
                'confirm': self._normalize_signal(
                    self._get_indicator(symbol, timeframe, confirm, count),
                    confirm
                ),
                'baseline': self._get_indicator(symbol, timeframe, base, count), # Baseline raw for price comparison
                'volume': self._normalize_signal(
                    self._get_indicator(symbol, timeframe, vol, count),
                    vol
                ),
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
            
            if len(df) < 50:
                logger.warning("  Too few rows for reliable test. Skipping.")
                continue

            # Generate Signals
            signals = self.validator.generate_signals(df, {})
            sig_count = np.count_nonzero(signals)
            
            if sig_count == 0:
                continue

            # Simulate
            trades = self.validator.simulate_trades(
                df, 
                signals, 
                atr_multiplier_sl=1.5,
                atr_multiplier_tp1=1.0
            )
            
            if not trades:
                continue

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
                logger.info(f"  FOUND ROBUST: {trigger['name']}/{confirm['name']} on {symbol} {timeframe}")
                logger.info(f"    In-Sample: WR {is_m['win_rate']:.1%} | Profit {is_m['total_profit']:.5f}")
                logger.info(f"    Out-Sample: WR {oos_m['win_rate']:.1%} | Profit {oos_m['total_profit']:.5f}")
                logger.info(f"    Robustness: {score:.2f} (Var: {variation:.1%})")
                
                candidate = {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "trigger": trigger,
                    "confirm": confirm,
                    "baseline": base,
                    "volume": vol,
                    "exit": exit_ind,
                    "metrics": metrics,
                    "timestamp": pd.Timestamp.now().isoformat()
                }
                self.candidates.append(candidate)
                self._save_candidates()

    def _save_candidates(self):
        """Persist candidates to JSON file"""
        with open(self.candidates_path, 'w') as f:
            json.dump(self.candidates, f, indent=2, default=str)

    def _normalize_signal(self, data, config):
        """Standardize indicator signals to 1 (bull), -1 (bear), 0 (none/neutral)"""
        if data is None: return None
        
        sig_type = config.get('signal_type', 'cross_zero')
        threshold = config.get('threshold', 0.0)
        
        signals = np.zeros_like(data)
        if sig_type == 'cross_zero':
            signals[data > threshold] = 1
            signals[data < -threshold] = -1
        elif sig_type == 'cross_level':
            signals[data > threshold] = 1
            signals[data < threshold] = -1 # Or neutral if preferred, but usually levels are binary
        elif sig_type == 'direction':
            diff = np.diff(data, prepend=data[0])
            signals[diff > threshold] = 1
            signals[diff < -threshold] = -1
        elif sig_type == 'threshold': # For Volume (Vol > 0 is in market)
            signals[data > threshold] = 1
            signals[data <= threshold] = 0
            
        return signals

    def _get_indicator(self, symbol, time, conf, count):
        # Wrapper to fetch from MT5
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
