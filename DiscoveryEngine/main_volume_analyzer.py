"""
Stage 4: Volume Discovery Analyzer (FIXED)
Finds the best volume indicator given trigger + confirmation + baseline from Stages 1-3.

Method:
- Load Stage 3 results
- Generate combined entry signals (all 3 components)
- For each volume indicator:
  - Filter signals: only keep when volume > threshold
  - Score filtered signals using 14-bar forward-looking analysis
- ALWAYS save at least 1 result per symbol
"""
import json
import logging
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from DiscoveryEngine.utils.timeframe_scaling import apply_timeframe_scaling

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("VolumeAnalyzer")

# Minimum signals required for statistical significance
MIN_SIGNALS = 30


class VolumeAnalyzer:
    """Analyzes volume quality via volume-based filtering"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "volume_analyzer.json")
        
        self.config = self._load_config(config_path)
        self.client = MT5Client()
        
        # Load Stage 3 results
        stage3_file = self.config.get('baseline_results_file', 'baseline_analysis_H1.json')
        stage3_path = str(Path(__file__).parent / "database" / stage3_file)
        self.stage3_results = self._load_stage3_results(stage3_path)
        
        # Output
        output_filename = self.config.get('output_file', 'volume_analysis.json')
        self.output_path = Path(__file__).parent / "database" / output_filename
        self.results = []
    
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            config = json.load(f)
        # Apply automatic timeframe scaling (H1 base -> target timeframe)
        return apply_timeframe_scaling(config)
    
    def _load_stage3_results(self, path: str) -> Dict:
        """Load best baseline combo per symbol from Stage 3

        Selection criteria: average_score (balanced - neither penalizes nor favors signal count)
        """
        with open(path, 'r') as f:
            all_results = json.load(f)

        # Group by symbol
        by_symbol = {}
        for r in all_results:
            sym = r['symbol']
            if sym not in by_symbol:
                by_symbol[sym] = []
            by_symbol[sym].append(r)

        # Select best per symbol by average_score (balanced)
        best = {}
        for sym, results in by_symbol.items():
            results.sort(key=lambda x: x['score']['average_score'], reverse=True)
            best[sym] = results[0]

        logger.info(f"Loaded {len(best)} results from Stage 3 (ranked by average_score)")
        return best
    
    def run(self):
        logger.info("=" * 60)
        logger.info("Stage 4: Volume Discovery Analyzer")
        logger.info("=" * 60)
        
        if not self.client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        try:
            settings = self.config['symbol_settings']
            symbols = settings['symbols']
            timeframe = settings['timeframe']
            count = settings['data_count']
            forward_bars = settings.get('forward_bars', 14)
            volumes = self.config['volumes']
            
            logger.info(f"Testing {len(volumes)} volume indicators on {len(symbols)} symbols")
            
            for symbol in symbols:
                if symbol not in self.stage3_results:
                    logger.warning(f"[{symbol}] No Stage 3 result, skipping")
                    continue
                logger.info(f"\n[{symbol}] Analyzing...")
                self._analyze_symbol(symbol, timeframe, count, forward_bars, volumes)
                
        except Exception as e:
            logger.error(f"Error: {e}", exc_info=True)
        finally:
            self.client.disconnect()
            self._save_results()
            logger.info(f"Complete. {len(self.results)} results saved.")
    
    def _analyze_symbol(self, symbol, timeframe, count, forward_bars, volumes):
        s3 = self.stage3_results[symbol]
        trigger = s3['trigger']
        confirmation = s3['confirmation']
        baseline = s3['baseline']
        s3_score = s3['score']['average_score']
        logger.info(
            f"  Trigger signal type: {trigger.get('signal_type', 'cross_zero')}, "
            f"Threshold: {trigger.get('threshold', 0.0)}"
        )
        logger.info(
            f"  Confirmation signal type: {confirmation.get('config', {}).get('signal_type', 'threshold')}, "
            f"Threshold: {confirmation.get('config', {}).get('threshold', 0.0)}"
        )
        
        # Get price data (extend with historical data if configured)
        use_historical = self.config.get('symbol_settings', {}).get('use_historical_data', True)
        price_data = self.client.get_price_data(symbol, timeframe, count, extend_with_historical=use_historical)
        if price_data is None:
            return

        effective_count = len(price_data)
        close = price_data['close'].values
        high = price_data['high'].values
        low = price_data['low'].values
        
        # Rebuild entry signals from Stage 3 components
        trig_data = self.client.get_indicator_data(
            symbol, timeframe, trigger['name'], trigger['params'], effective_count,
            extend_with_historical=use_historical
        )
        conf_data = self.client.get_indicator_data(
            symbol, timeframe, confirmation['name'], confirmation['params'], effective_count,
            extend_with_historical=use_historical
        )
        
        if trig_data is None or conf_data is None:
            return
            
        if len(trig_data) != len(close):
            logger.warning(f"  Trigger/price length mismatch ({len(trig_data)} vs {len(close)})")

        trig_signals = self._detect_trigger_signals(
            trig_data,
            signal_type=trigger.get('signal_type', 'cross_zero'),
            threshold=trigger.get('threshold', 0.0)
        )
        conf_state = self._get_state(conf_data, confirmation.get('config', {}))

        # Align lengths defensively to avoid index errors if any indicator returns shorter data
        min_len = min(len(close), len(trig_signals), len(conf_state))
        if min_len < len(close) or min_len < len(trig_signals) or min_len < len(conf_state):
            logger.warning(
                f"  Length mismatch (price={len(close)}, trig={len(trig_signals)}, conf={len(conf_state)}). "
                f"Truncating to {min_len}."
            )
            close = close[:min_len]
            high = high[:min_len]
            low = low[:min_len]
            trig_signals = trig_signals[:min_len]
            conf_state = conf_state[:min_len]
        
        # Trig + Conf combined
        entry_signals = np.zeros_like(trig_signals)
        for i in range(len(trig_signals)):
            if trig_signals[i] != 0 and trig_signals[i] == conf_state[i]:
                entry_signals[i] = trig_signals[i]
        
        # Add baseline filter if not NONE
        if baseline['name'] != 'NONE':
            bl_data = self.client.get_indicator_data(
                symbol, timeframe, baseline['name'], baseline['params'], effective_count,
                extend_with_historical=use_historical
            )
            if bl_data is not None:
                if len(bl_data) != len(entry_signals):
                    min_len_bl = min(len(bl_data), len(entry_signals))
                    logger.warning(
                        f"  Baseline length mismatch (bl={len(bl_data)}, signals={len(entry_signals)}). "
                        f"Truncating to {min_len_bl}."
                    )
                    bl_data = bl_data[:min_len_bl]
                    entry_signals = entry_signals[:min_len_bl]
                    close = close[:min_len_bl]
                    high = high[:min_len_bl]
                    low = low[:min_len_bl]

                for i in range(len(entry_signals)):
                    if entry_signals[i] == 1 and close[i] <= bl_data[i]:
                        entry_signals[i] = 0
                    elif entry_signals[i] == -1 and close[i] >= bl_data[i]:
                        entry_signals[i] = 0
        
        entry_count = np.count_nonzero(entry_signals)
        logger.info(f"  Entry signals (Trig+Conf+Base): {entry_count}")
        
        # Track ALL results for this symbol
        symbol_results = []

        for vol_config in volumes:
            vol_name = vol_config['name']
            vol_threshold = vol_config.get('threshold', 0)
            param_sets = self._generate_params(vol_config.get('param_ranges', {}))
            
            for params in param_sets:
                try:
                    vol_data = self.client.get_indicator_data(
                        symbol, timeframe, vol_name, params, effective_count,
                        extend_with_historical=use_historical
                    )
                    if vol_data is None:
                        continue

                    if len(vol_data) != len(entry_signals):
                        min_len_vol = min(len(vol_data), len(entry_signals))
                        logger.warning(
                            f"    {vol_name} length mismatch (vol={len(vol_data)}, signals={len(entry_signals)}). "
                            f"Truncating to {min_len_vol}."
                        )
                        vol_data = vol_data[:min_len_vol]
                        filtered = np.zeros(min_len_vol, dtype=entry_signals.dtype)
                        entry_slice = entry_signals[:min_len_vol]
                    else:
                        filtered = np.zeros_like(entry_signals)
                        entry_slice = entry_signals
                    
                    # Filter by volume > threshold
                    for i in range(len(filtered)):
                        if entry_slice[i] != 0 and abs(vol_data[i]) > vol_threshold:
                            filtered[i] = entry_slice[i]
                    
                    filt_count = np.count_nonzero(filtered)
                    score = self._score_signals(filtered, close, high, low, forward_bars) if filt_count > 0 else {'signal_count': 0, 'average_score': 0, 'favorable_rate': 0, 'insufficient_data': True}
                    
                    improvement = ((score['average_score'] - s3_score) / abs(s3_score)) * 100 if s3_score != 0 else 0
                    
                    result = {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'bars_tested': len(price_data),
                        'trigger': trigger,
                        'confirmation': confirmation,
                        'baseline': baseline,
                        'volume': {'name': vol_name, 'params': params, 'threshold': vol_threshold},
                        'combined_signal_count': int(filt_count),
                        'score': score,
                        'improvement_pct': improvement,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    # Add to results list (save ALL, not just best)
                    symbol_results.append(result)

                    if filt_count > 0:
                        logger.info(f"    {vol_name} {params}: {filt_count} signals, Score: {score['average_score']:.3f}")
                        
                except Exception as e:
                    logger.error(f"    Error: {e}")
        
        # Save results (all or top N per symbol)
        if symbol_results:
            # Use average_score for balanced ranking (neither penalizes nor favors signal count)
            ranking_method = self.config.get('ranking_method', 'average_score')
            symbol_results.sort(key=lambda x: x['score'].get(ranking_method, x['score']['average_score']), reverse=True)

            top_n = self.config.get('top_n_per_symbol', 0)
            if top_n <= 0:
                self.results.extend(symbol_results)
            else:
                self.results.extend(symbol_results[:top_n])

            logger.info(f"  Found {len(symbol_results)} configurations (ranked by {ranking_method})")
            if symbol_results:
                best = symbol_results[0]
                logger.info(f"  BEST: {best['volume']['name']} {best['volume']['params']} - Score: {best['score']['average_score']:.3f}")
        else:
            # Fallback: keep Stage 3 result with no volume filter
            self.results.append({
                'symbol': symbol, 'timeframe': timeframe, 'bars_tested': len(price_data),
                'trigger': trigger, 'confirmation': confirmation, 'baseline': baseline,
                'volume': {'name': 'NONE', 'params': {}, 'threshold': 0},
                'combined_signal_count': int(entry_count),
                'score': s3['score'], 'improvement_pct': 0, 'timestamp': datetime.now().isoformat()
            })
            logger.warning(f"  No volume results found")

    def _detect_trigger_signals(self, data, signal_type: str, threshold: float):
        signals = np.zeros_like(data)
        if signal_type == 'cross_zero':
            for i in range(1, len(data)):
                if data[i-1] <= threshold and data[i] > threshold: signals[i] = 1
                elif data[i-1] >= -threshold and data[i] < -threshold: signals[i] = -1
        elif signal_type == 'cross_level':
            for i in range(1, len(data)):
                if data[i-1] < threshold and data[i] >= threshold: signals[i] = 1
                elif data[i-1] > threshold and data[i] <= threshold: signals[i] = -1
        elif signal_type == 'threshold':
            signals[data > threshold] = 1
            signals[data <= threshold] = 0
        return signals

    def _get_state(self, data, config):
        threshold = config.get('threshold', 0.0)
        state = np.zeros_like(data)
        signal_type = config.get('signal_type', 'threshold')
        if signal_type == 'threshold':
            state[data > threshold] = 1
            state[data <= threshold] = 0
        elif signal_type == 'cross_zero':
            state[data > threshold] = 1
            state[data < -threshold] = -1
        else:
            state[data > threshold] = 1
            state[data < threshold] = -1
        return state

    def _generate_params(self, ranges):
        if not ranges: return [{}]
        sets = []
        for key, r in ranges.items():
            if isinstance(r, list) and len(r) == 3:
                for v in range(r[0], r[1]+1, r[2]): sets.append({key: v})
        return sets if sets else [{}]

    def _score_signals(self, signals, close, high, low, forward_bars):
        scores = []
        for i in range(len(signals) - forward_bars):
            if signals[i] == 0: continue
            d = signals[i]
            fc, fh, fl = close[i+1:i+1+forward_bars], high[i+1:i+1+forward_bars], low[i+1:i+1+forward_bars]
            ep = close[i]
            mf = (np.max(fh) - ep) if d == 1 else (ep - np.min(fl))
            ma = (ep - np.min(fl)) if d == 1 else (np.max(fh) - ep)
            dur = sum(1 for c in fc if (c > ep if d == 1 else c < ep))
            mag = ((mf - ma) / ep) * 100
            scores.append({'s': mag * (1 + dur/forward_bars), 'm': mag, 'd': dur/forward_bars})
        if not scores:
            return {'signal_count': 0, 'average_score': 0, 'favorable_rate': 0,
                    'signal_weighted_score': 0, 'opportunity_score': 0, 'total_score': 0, 'insufficient_data': True}

        # Require minimum signals for statistical significance
        if len(scores) < MIN_SIGNALS:
            return {
                'signal_count': len(scores),
                'average_score': 0,
                'favorable_rate': 0,
                'insufficient_data': True,
                'reason': f'Insufficient signals: {len(scores)} < {MIN_SIGNALS}'
            }

        avg_score = np.mean([s['s'] for s in scores])
        favorable_rate = sum(1 for s in scores if s['s'] > 0) / len(scores)

        # Include all scoring metrics for completeness
        return {
            'signal_count': len(scores),
            'average_score': avg_score,
            'favorable_rate': favorable_rate,
            'signal_weighted_score': avg_score * np.log10(len(scores) + 1),
            'opportunity_score': favorable_rate * len(scores),
            'total_score': avg_score * len(scores),
            'insufficient_data': False
        }

    def _save_results(self):
        def _json_default(obj):
            if hasattr(obj, "item"):
                return obj.item()
            return str(obj)

        with open(self.output_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=_json_default)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='volume_analyzer_H1')
    args = parser.parse_args()
    if Path(args.config).exists():
        config_path = Path(args.config)
    else:
        config_path = Path(__file__).parent / "config" / f"{args.config}.json"
    VolumeAnalyzer(str(config_path)).run()
