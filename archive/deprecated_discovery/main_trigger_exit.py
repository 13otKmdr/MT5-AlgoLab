"""
Trigger/Exit Discovery Engine (Simplified)
Only discovers Trigger and Exit indicators - Baseline, Confirmation, and Volume are FIXED.

This reduces combinations from ~10,000 to ~300 per symbol (97% reduction).
"""
import json
import logging
import itertools
from pathlib import Path
from typing import Dict
import pandas as pd
import numpy as np
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from bridge.mt5_client import MT5Client
from logic.nnfx_validation import NNFXValidator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("TriggerExitDiscovery")


class TriggerExitDiscoveryEngine:
    """Simplified discovery engine - only finds optimal Trigger/Exit pairs"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "trigger_exit_discovery_H1.json")
        
        self.config = self._load_config(config_path)
        self.client = MT5Client()
        self.validator = NNFXValidator()
        
        # Output file for candidates
        output_filename = self.config.get('output_file', 'trigger_exit_candidates.json')
        self.candidates_path = Path(__file__).parent / "database" / output_filename
        self.candidates_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing candidates for resume capability
        if self.candidates_path.exists() and self.candidates_path.stat().st_size > 0:
            try:
                with open(self.candidates_path, 'r') as f:
                    self.candidates = json.load(f)
                logger.info(f"Loaded {len(self.candidates)} existing candidates for resume.")
            except json.JSONDecodeError:
                self.candidates = []
        else:
            self.candidates = []
    
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            return json.load(f)
    
    def run(self):
        logger.info("=" * 60)
        logger.info("Starting Trigger/Exit Discovery Engine")
        logger.info("=" * 60)
        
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
            
            # Components
            comps = self.config['components']
            triggers = comps['triggers']
            exits = comps['exits']
            
            # Fixed components (not part of discovery)
            fixed_baseline = comps.get('fixed_baseline', {"name": "EMA", "params": {"period": 200}})
            fixed_confirm = comps.get('fixed_confirmation', {"name": "ADX", "params": {"period": 14}, "signal_type": "threshold", "threshold": 25.0})
            fixed_volume = comps.get('fixed_volume', {"name": "WAE", "params": {"sensitivity": 150}, "threshold": 0})
            
            # Generate Trigger × Exit combinations only
            combos = list(itertools.product(triggers, exits))
            
            logger.info(f"Triggers: {len(triggers)} | Exits: {len(exits)}")
            logger.info(f"Combinations per symbol: {len(combos)}")
            logger.info(f"Total symbols: {len(symbols)} | Timeframes: {timeframes}")
            logger.info(f"Total combinations: {len(combos) * len(symbols) * len(timeframes)}")
            logger.info("-" * 60)
            
            for symbol in symbols:
                for tf in timeframes:
                    # Resume check
                    if self._is_processed(symbol, tf):
                        logger.info(f"[SKIP] {symbol} {tf} - Already processed")
                        continue
                    
                    logger.info(f"[SCAN] {symbol} on {tf} - {len(combos)} combinations")
                    self._process_symbol(
                        symbol, tf, count, combos,
                        fixed_baseline, fixed_confirm, fixed_volume
                    )
        
        finally:
            self.client.disconnect()
            logger.info("=" * 60)
            logger.info(f"Discovery complete. Total candidates: {len(self.candidates)}")
            logger.info("=" * 60)
    
    def _is_processed(self, symbol, timeframe):
        """Check if symbol/timeframe already has candidates"""
        for c in self.candidates:
            if c['symbol'] == symbol and c['timeframe'] == timeframe:
                return True
        return False
    
    def _process_symbol(self, symbol, timeframe, count, combos, fixed_baseline, fixed_confirm, fixed_volume):
        # 1. Fetch price data
        price_data = self.client.get_price_data(symbol, timeframe, count)
        if price_data is None:
            logger.warning(f"  Could not fetch price data for {symbol} {timeframe}")
            return
        
        price_data['atr'] = self._calculate_atr(price_data, 14)
        
        # 2. Pre-fetch all indicators (triggers + exits + fixed components)
        comps = self.config['components']
        all_indicators = comps['triggers'] + comps['exits'] + [fixed_baseline, fixed_confirm, fixed_volume]
        
        indicator_cache = {}
        unique_indicators = {}
        
        for ind in all_indicators:
            params_key = json.dumps(ind.get('params', {}), sort_keys=True)
            key = (ind['name'], params_key)
            if key not in unique_indicators:
                unique_indicators[key] = ind
        
        logger.info(f"  Pre-fetching {len(unique_indicators)} indicators...")
        
        for key, ind_config in unique_indicators.items():
            raw_data = self._get_indicator(symbol, timeframe, ind_config, count)
            if raw_data is not None:
                indicator_cache[key] = raw_data
            else:
                logger.warning(f"  Failed to fetch: {ind_config['name']}")
        
        # Get fixed component cache keys
        baseline_key = (fixed_baseline['name'], json.dumps(fixed_baseline.get('params', {}), sort_keys=True))
        confirm_key = (fixed_confirm['name'], json.dumps(fixed_confirm.get('params', {}), sort_keys=True))
        volume_key = (fixed_volume['name'], json.dumps(fixed_volume.get('params', {}), sort_keys=True))
        
        # 3. Test all trigger/exit combinations
        tested = 0
        found = 0
        
        for trigger, exit_ind in combos:
            tested += 1
            
            trigger_key = (trigger['name'], json.dumps(trigger.get('params', {}), sort_keys=True))
            exit_key = (exit_ind['name'], json.dumps(exit_ind.get('params', {}), sort_keys=True))
            
            # Check all required indicators are cached
            required_keys = [trigger_key, exit_key, baseline_key, confirm_key, volume_key]
            if not all(k in indicator_cache for k in required_keys):
                continue
            
            # Build component data
            components_data = {
                'trigger': self._normalize_signal(indicator_cache[trigger_key].copy(), trigger),
                'confirm': self._normalize_signal(indicator_cache[confirm_key].copy(), fixed_confirm),
                'baseline': indicator_cache[baseline_key].copy(),
                'volume': self._normalize_signal(indicator_cache[volume_key].copy(), fixed_volume),
                'exit': indicator_cache[exit_key].copy()
            }
            
            data_dict = {
                'close': price_data['close'].values,
                'high': price_data['high'].values,
                'low': price_data['low'].values,
                'atr': price_data['atr'].values,
                'time': price_data['time'].values
            }
            data_dict.update(components_data)
            
            # Align and validate
            df = self.validator.align_data(data_dict)
            
            if len(df) < 50:
                continue
            
            signals = self.validator.generate_signals(df, {})
            if np.count_nonzero(signals) == 0:
                continue
            
            trades = self.validator.simulate_trades(
                df, signals,
                atr_multiplier_sl=1.5,
                atr_multiplier_tp1=1.0
            )
            
            if not trades:
                continue
            
            metrics = self.validator.calculate_interleaved_metrics(trades)
            
            if metrics['passed']:
                found += 1
                is_m = metrics['is_metrics']
                oos_m = metrics['oos_metrics']
                
                logger.info(f"  [FOUND] {trigger['name']} -> {exit_ind['name']}")
                logger.info(f"    IS: WR {is_m['win_rate']:.1%} | OOS: WR {oos_m['win_rate']:.1%} | Robustness: {metrics['robustness_score']:.2f}")
                
                candidate = {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "trigger": trigger,
                    "exit": exit_ind,
                    "fixed_components": {
                        "baseline": fixed_baseline,
                        "confirmation": fixed_confirm,
                        "volume": fixed_volume
                    },
                    "metrics": metrics,
                    "timestamp": datetime.now().isoformat()
                }
                self.candidates.append(candidate)
                self._save_candidates()
        
        logger.info(f"  [DONE] {symbol} {timeframe}: {found}/{tested} robust pairs found")
    
    def _save_candidates(self):
        with open(self.candidates_path, 'w') as f:
            json.dump(self.candidates, f, indent=2, default=str)
    
    def _normalize_signal(self, data, config):
        if data is None:
            return None
        
        sig_type = config.get('signal_type', 'cross_zero')
        threshold = config.get('threshold', 0.0)
        
        signals = np.zeros_like(data)
        if sig_type == 'cross_zero':
            signals[data > threshold] = 1
            signals[data < -threshold] = -1
        elif sig_type == 'cross_level':
            signals[data > threshold] = 1
            signals[data < threshold] = -1
        elif sig_type == 'threshold':
            signals[data > threshold] = 1
            signals[data <= threshold] = 0
        
        return signals
    
    def _get_indicator(self, symbol, timeframe, conf, count):
        return self.client.get_indicator_data(symbol, timeframe, conf['name'], conf.get('params', {}), count)
    
    def _calculate_atr(self, df, period=14):
        high = df['high']
        low = df['low']
        close = df['close'].shift(1)
        tr = pd.concat([high - low, abs(high - close), abs(low - close)], axis=1).max(axis=1)
        return tr.rolling(period).mean()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Trigger/Exit Discovery')
    parser.add_argument('--config', type=str, default='trigger_exit_discovery_H1',
                        help='Config name without .json')
    args = parser.parse_args()
    
    config_path = Path(__file__).parent / "config" / f"{args.config}.json"
    
    if not config_path.exists():
        print(f"Config not found: {config_path}")
        sys.exit(1)
    
    engine = TriggerExitDiscoveryEngine(config_path=str(config_path))
    engine.run()
