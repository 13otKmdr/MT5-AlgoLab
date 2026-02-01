"""
NNFX Discovery Engine Runner
Orchestrates the testing of 5-component strategies

OPTIMIZATION: Pre-fetches and caches all indicators before the combination loop
to avoid redundant MT5 calls. This reduces O(n^5 * indicators) to O(n * indicators).
"""
import argparse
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
from DiscoveryEngine.utils.atomic_file import atomic_write_json

# Import symbol normalization for canonical output
try:
    from execution.symbol_config import get_canonical_symbol
    _SYMBOL_NORMALIZATION_AVAILABLE = True
except ImportError:
    _SYMBOL_NORMALIZATION_AVAILABLE = False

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

        self.save_batch_size = self.config.get('save_batch_size', 50)
        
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
                comps['volumes']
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
            # Ensure any remaining candidates are saved on exit
            if self.candidates:
                self._save_candidates()
            self.client.disconnect()

    def _is_processed(self, symbol, timeframe):
        """Check if we already have robust candidates for this pair"""
        # Normalize symbol for comparison (in case existing candidates use different format)
        canonical = get_canonical_symbol(symbol) if _SYMBOL_NORMALIZATION_AVAILABLE else symbol
        for c in self.candidates:
            # Normalize both for comparison
            c_symbol = get_canonical_symbol(c['symbol']) if _SYMBOL_NORMALIZATION_AVAILABLE else c['symbol']
            if c_symbol == canonical and c['timeframe'] == timeframe:
                return True
        return False

    def _process_symbol(self, symbol, timeframe, count, combos):
        logger.info(f"Processing {symbol}...")
        
        # 1. Fetch Price Data ONCE (OHLC + calculate ATR)
        price_data = self.client.get_price_data(symbol, timeframe, count)
        if price_data is None: 
            logger.warning(f"Could not fetch price data for {symbol} {timeframe}")
            return

        price_data['atr'] = self._calculate_atr(price_data, 14)

        # 2. PRE-FETCH ALL UNIQUE INDICATORS (CACHING)
        # This is the key optimization - fetch each indicator only ONCE per symbol/timeframe
        comps = self.config['components']
        indicator_cache = {}
        
        # Collect all unique indicator configs across all component types
        all_indicators = []
        for comp_list in [comps['triggers'], comps['confirmations'], comps['baselines'], comps['volumes']]:
            all_indicators.extend(comp_list)
        
        # Deduplicate by (name, params) tuple
        unique_indicators = {}
        for ind in all_indicators:
            # Create a hashable key from name and params
            params_key = json.dumps(ind.get('params', {}), sort_keys=True)
            key = (ind['name'], params_key)
            if key not in unique_indicators:
                unique_indicators[key] = ind
        
        logger.info(f"  Pre-fetching {len(unique_indicators)} unique indicators...")
        
        for key, ind_config in unique_indicators.items():
            raw_data = self._get_indicator(symbol, timeframe, ind_config, count)
            if raw_data is not None:
                indicator_cache[key] = raw_data
            else:
                logger.warning(f"  Failed to fetch: {ind_config['name']}")
        
        logger.info(f"  Cached {len(indicator_cache)} indicators. Starting {len(combos)} combo tests...")

        # 3. Iterate Combos using CACHED data
        tested = 0
        found = 0
        for trigger, confirm, base, vol in combos:
            tested += 1
            if tested % 1000 == 0:
                logger.info(f"  Progress: {tested}/{len(combos)} combos tested, {found} robust found")
            
            # Build cache keys
            def get_cache_key(ind):
                params_key = json.dumps(ind.get('params', {}), sort_keys=True)
                return (ind['name'], params_key)
            
            trigger_key = get_cache_key(trigger)
            confirm_key = get_cache_key(confirm)
            base_key = get_cache_key(base)
            vol_key = get_cache_key(vol)
            
            # Check if all required indicators are cached
            missing_keys = []
            for k, name in [(trigger_key, 'trigger'), (confirm_key, 'confirm'), 
                            (base_key, 'baseline'), (vol_key, 'volume')]:
                if k not in indicator_cache:
                    missing_keys.append(name)
            
            if missing_keys:
                continue
            
            # Fetch from cache and normalize
            components_data = {
                'trigger': self._normalize_signal(indicator_cache[trigger_key], trigger),
                'confirm': self._normalize_signal(indicator_cache[confirm_key], confirm),
                'baseline': indicator_cache[base_key],  # Baseline raw for price comparison
                'volume': self._normalize_signal(indicator_cache[vol_key], vol)
            }
                
            data_dict = {
                'close': price_data['close'].values,
                'high': price_data['high'].values,
                'low': price_data['low'].values,
                'atr': price_data['atr'].values,
                'time': price_data['time'].values,
                'exit': np.zeros(len(price_data['close']), dtype=int) # Dummy exit for validator
            }
            data_dict.update(components_data)
                
            # Align (Numpy)
            aligned_data = self.validator.align_data_numpy(data_dict)
            
            if len(aligned_data['close']) < 50:
                continue

            # Generate Signals
            signals = self.validator.generate_signals(aligned_data, {})
            sig_count = np.count_nonzero(signals)
            
            if sig_count == 0:
                continue

            # Simulate
            trades = self.validator.simulate_trades(
                aligned_data,
                signals, 
                atr_multiplier_sl=1.5,
                atr_multiplier_tp1=1.0
            )
            
            if not trades:
                continue

            metrics = self.validator.calculate_interleaved_metrics(trades)
            
            # Robustness Filter
            passed = metrics['passed']
            
            if passed:
                found += 1
                is_m = metrics['is_metrics']
                oos_m = metrics['oos_metrics']
                score = metrics['robustness_score']
                variation = metrics['variation_pct']

                # Normalize symbol for output (use canonical name)
                output_symbol = get_canonical_symbol(symbol) if _SYMBOL_NORMALIZATION_AVAILABLE else symbol

                logger.info(f"  FOUND ROBUST: {trigger['name']}/{confirm['name']} on {symbol} {timeframe}")
                logger.info(f"    In-Sample: WR {is_m['win_rate']:.1%} | Profit {is_m['total_profit']:.5f}")
                logger.info(f"    Out-Sample: WR {oos_m['win_rate']:.1%} | Profit {oos_m['total_profit']:.5f}")
                logger.info(f"    Robustness: {score:.2f} (Var: {variation:.1%})")

                candidate = {
                    "symbol": output_symbol,
                    "timeframe": timeframe,
                    "trigger": trigger,
                    "confirm": confirm,
                    "baseline": base,
                    "volume": vol,
                    "exit": None,
                    "metrics": metrics,
                    "timestamp": pd.Timestamp.now().isoformat()
                }
                self.candidates.append(candidate)

                # Batch save optimization
                if (len(self.candidates) - getattr(self, '_last_saved_count', len(self.candidates))) >= self.save_batch_size:
                    self._save_candidates()

        # Ensure end of processing save if we found anything new
        if len(self.candidates) > getattr(self, '_last_saved_count', 0):
            self._save_candidates()
        
        logger.info(f"  Completed {symbol} {timeframe}: {found} robust strategies found")

    def _save_candidates(self):
        """Persist candidates to JSON file"""
        atomic_write_json(self.candidates_path, self.candidates, indent=2, default=str)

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
            signals[data < threshold] = -1
        elif sig_type == 'direction':
            diff = np.diff(data, prepend=data[0])
            signals[diff > threshold] = 1
            signals[diff < -threshold] = -1
        elif sig_type == 'threshold':  # For Volume (Vol > 0 is in market)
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
        # Optimization: Use np.maximum which is significantly faster than pd.concat + max
        # Note: Use np.fmax to ignore NaNs (matches pandas behavior)
        tr = np.fmax(high - low, np.fmax((high - close).abs(), (low - close).abs()))
        return tr.rolling(period).mean()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run NNFX Discovery Engine")
    parser.add_argument("--config", help="Path to configuration JSON file")
    args = parser.parse_args()

    config_path = args.config if args.config else None
    
    Runner = NNFXDiscoveryEngine(config_path)
    Runner.run()
