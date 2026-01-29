"""
Stage 2: Confirmation Discovery Analyzer (FIXED)
Finds the best confirmation indicator given the best trigger from Stage 1.

CORRECT Method:
- Load best trigger for each symbol from Stage 1 results
- Generate trigger signals (crossover events)
- For each confirmation indicator:
  - Get the CURRENT STATE (bullish/bearish) at each bar
  - Filter trigger signals: keep only where confirmation state agrees with trigger direction
  - Score the filtered signals using 14-bar forward-looking analysis
- ALWAYS save at least 1 result per symbol (best-scoring confirmation)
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
logger = logging.getLogger("ConfirmationAnalyzer")

# Minimum signals required for statistical significance
MIN_SIGNALS = 30


class ConfirmationAnalyzer:
    """Analyzes confirmation quality via state-based signal filtering"""
    
    def __init__(self, config_path: str = None, trigger_results_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "confirmation_analyzer.json")
        
        self.config = self._load_config(config_path)
        self.client = MT5Client()
        
        # Load Stage 1 (Trigger) results
        if trigger_results_path is None:
            trigger_results_path = str(Path(__file__).parent / "database" / self.config.get('trigger_results_file', 'trigger_analysis_H1.json'))
        
        self.trigger_results = self._load_trigger_results(trigger_results_path)
        
        # Output
        output_filename = self.config.get('output_file', 'confirmation_analysis.json')
        self.output_path = Path(__file__).parent / "database" / output_filename
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.results = []
    
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            config = json.load(f)
        # Apply automatic timeframe scaling (H1 base -> target timeframe)
        return apply_timeframe_scaling(config)
    
    def _load_trigger_results(self, path: str) -> Dict:
        """Load best trigger per symbol from Stage 1

        Selection criteria: signal_weighted_score (favors more signals)
        """
        with open(path, 'r') as f:
            all_results = json.load(f)

        # Group by symbol
        by_symbol = {}
        for result in all_results:
            symbol = result['symbol']
            if symbol not in by_symbol:
                by_symbol[symbol] = []
            by_symbol[symbol].append(result)

        # Select best per symbol by signal_weighted_score
        best_per_symbol = {}
        for symbol, results in by_symbol.items():
            results.sort(key=lambda x: x['score'].get('signal_weighted_score', x['score']['average_score']), reverse=True)
            best_per_symbol[symbol] = results[0]

        logger.info(f"Loaded {len(best_per_symbol)} best triggers from Stage 1 (ranked by signal_weighted_score)")
        return best_per_symbol
    
    def run(self):
        logger.info("=" * 60)
        logger.info("Stage 2: Confirmation Discovery Analyzer")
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
            
            confirmations = self.config['confirmations']
            
            logger.info(f"Testing {len(confirmations)} confirmations on {len(symbols)} symbols")
            logger.info(f"Forward bars: {forward_bars}")
            logger.info("-" * 60)
            
            for symbol in symbols:
                if symbol not in self.trigger_results:
                    logger.warning(f"[{symbol}] No trigger found in Stage 1, skipping")
                    continue
                
                logger.info(f"\n[{symbol}] Starting analysis...")
                self._analyze_symbol(symbol, timeframe, count, forward_bars, confirmations)
            
        except Exception as e:
            logger.error(f"Error during analysis: {e}", exc_info=True)
        finally:
            self.client.disconnect()
            self._save_results()
            
            logger.info("=" * 60)
            logger.info(f"Analysis complete. Total results: {len(self.results)}")
            logger.info("=" * 60)
    
    def _analyze_symbol(self, symbol: str, timeframe: str, count: int, forward_bars: int, confirmations: List[Dict]):
        # Get best trigger from Stage 1
        best_trigger = self.trigger_results[symbol]
        trigger_indicator = best_trigger['indicator']
        trigger_params = best_trigger['params']
        trigger_signal_type = best_trigger.get('signal_type', 'cross_zero')
        trigger_threshold = best_trigger.get('threshold', 0.0)
        trigger_baseline_score = best_trigger['score']['average_score']
        
        logger.info(f"  Best Trigger: {trigger_indicator} {trigger_params} (Score: {trigger_baseline_score:.3f})")
        logger.info(f"  Trigger signal type: {trigger_signal_type}, Threshold: {trigger_threshold}")
        
        # Get price data (extend with historical data if configured)
        use_historical = self.config.get('symbol_settings', {}).get('use_historical_data', True)
        price_data = self.client.get_price_data(symbol, timeframe, count, extend_with_historical=use_historical)
        if price_data is None:
            logger.warning(f"  Could not fetch price data for {symbol}")
            return

        effective_count = len(price_data)
        close = price_data['close'].values
        high = price_data['high'].values
        low = price_data['low'].values
        
        # Get trigger indicator data and generate crossover signals
        trigger_data = self.client.get_indicator_data(
            symbol, timeframe, trigger_indicator, trigger_params, effective_count,
            extend_with_historical=use_historical
        )
        if trigger_data is None:
            logger.error(f"  Failed to fetch trigger data")
            return
        
        if len(trigger_data) != len(close):
            logger.warning(f"  Trigger/price length mismatch ({len(trigger_data)} vs {len(close)})")

        trigger_signals = self._detect_trigger_signals(
            trigger_data,
            signal_type=trigger_signal_type,
            threshold=trigger_threshold
        )
        trigger_signal_count = np.count_nonzero(trigger_signals)
        logger.info(f"  Trigger generates {trigger_signal_count} signals")
        
        if trigger_signal_count == 0:
            logger.warning(f"  No trigger signals, skipping symbol")
            return
        
        # Track ALL results for this symbol
        symbol_results = []

        for confirmation_config in confirmations:
            conf_name = confirmation_config['name']
            param_ranges = confirmation_config.get('param_ranges', {})
            
            param_sets = self._generate_param_sets(param_ranges)
            if not param_sets:
                param_sets = [{}]
            
            for params in param_sets:
                try:
                    conf_data = self.client.get_indicator_data(
                        symbol, timeframe, conf_name, params, effective_count,
                        extend_with_historical=use_historical
                    )
                    if conf_data is None:
                        continue
                    
                    # Get confirmation STATE (not crossover)
                    # State: +1 = bullish state, -1 = bearish state
                    conf_state = self._get_confirmation_state(conf_data, confirmation_config)
                    
                    # Filter trigger signals by confirmation state
                    # Trigger long (+1) only valid if confirmation is bullish (+1)
                    # Trigger short (-1) only valid if confirmation is bearish (-1)
                    combined_signals = np.zeros_like(trigger_signals)
                    for i in range(len(trigger_signals)):
                        if trigger_signals[i] != 0:
                            if trigger_signals[i] == conf_state[i]:
                                combined_signals[i] = trigger_signals[i]
                    
                    combined_count = np.count_nonzero(combined_signals)
                    
                    # Score the combined signals (even if 0 signals, score = 0)
                    if combined_count > 0:
                        score = self._score_signals(combined_signals, close, high, low, forward_bars)
                    else:
                        score = {'signal_count': 0, 'average_score': 0, 'favorable_rate': 0, 'avg_duration': 0, 'avg_magnitude': 0, 'insufficient_data': True}
                    
                    improvement = ((score['average_score'] - trigger_baseline_score) / abs(trigger_baseline_score)) * 100 if trigger_baseline_score != 0 else 0
                    
                    result = {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'bars_tested': len(price_data),
                        'trigger': {
                            'name': trigger_indicator,
                            'params': trigger_params,
                            'signal_type': trigger_signal_type,
                            'threshold': trigger_threshold
                        },
                        'confirmation': {
                            'name': conf_name,
                            'params': params,
                            'config': confirmation_config  # Store signal_type, threshold etc
                        },
                        'combined_signal_count': int(combined_count),
                        'score': score,
                        'improvement_pct': improvement,
                        'signal_retention_pct': (combined_count / trigger_signal_count) * 100 if trigger_signal_count > 0 else 0,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    # Add to results list (save ALL, not just best)
                    symbol_results.append(result)

                    if combined_count > 0:
                        logger.info(f"    {conf_name} {params}: {combined_count} signals, Score: {score['average_score']:.3f} ({improvement:+.1f}%)")
                        
                except Exception as e:
                    logger.error(f"    Error testing {conf_name} {params}: {e}")
                    continue
        
        # Save results (all or top N per symbol)
        if symbol_results:
            # Get ranking method from config (default: signal_weighted_score)
            ranking_method = self.config.get('ranking_method', 'signal_weighted_score')
            if ranking_method not in ['average_score', 'signal_weighted_score', 'opportunity_score', 'total_score']:
                ranking_method = 'signal_weighted_score'

            symbol_results.sort(key=lambda x: x['score'].get(ranking_method, x['score']['average_score']), reverse=True)

            top_n = self.config.get('top_n_per_symbol', 0)
            if top_n <= 0:
                # Save ALL results
                self.results.extend(symbol_results)
            else:
                self.results.extend(symbol_results[:top_n])

            logger.info(f"  Found {len(symbol_results)} configurations (ranked by {ranking_method})")
            if symbol_results:
                best = symbol_results[0]
                logger.info(f"  BEST: {best['confirmation']['name']} {best['confirmation']['params']} - Score: {best['score']['average_score']:.3f}")
        else:
            # Fallback: save trigger-only result
            fallback_score = self._score_signals(trigger_signals, close, high, low, forward_bars)
            self.results.append({
                'symbol': symbol,
                'timeframe': timeframe,
                'bars_tested': len(price_data),
                'trigger': {
                    'name': trigger_indicator,
                    'params': trigger_params,
                    'signal_type': trigger_signal_type,
                    'threshold': trigger_threshold
                },
                'confirmation': {'name': 'NONE', 'params': {}, 'config': {}},
                'combined_signal_count': int(trigger_signal_count),
                'score': fallback_score,
                'improvement_pct': 0,
                'signal_retention_pct': 100,
                'timestamp': datetime.now().isoformat()
            })
            logger.warning(f"  No confirmation results found, using trigger-only")

    def _detect_trigger_signals(self, data: np.ndarray, signal_type: str, threshold: float) -> np.ndarray:
        """Detect trigger signals using its configured signal_type."""
        signals = np.zeros_like(data)
        if signal_type == 'cross_zero':
            for i in range(1, len(data)):
                if data[i-1] <= threshold and data[i] > threshold:
                    signals[i] = 1  # Cross above zero = long
                elif data[i-1] >= -threshold and data[i] < -threshold:
                    signals[i] = -1  # Cross below zero = short
        elif signal_type == 'cross_level':
            for i in range(1, len(data)):
                if data[i-1] < threshold and data[i] >= threshold:
                    signals[i] = 1
                elif data[i-1] > threshold and data[i] <= threshold:
                    signals[i] = -1
        elif signal_type == 'threshold':
            signals[data > threshold] = 1
            signals[data <= threshold] = 0
        return signals

    def _get_confirmation_state(self, data: np.ndarray, config: Dict) -> np.ndarray:
        """
        Get the CURRENT STATE of the confirmation indicator.
        
        Returns +1 for bullish state, -1 for bearish state, 0 for neutral.
        
        This is different from crossover detection - we want to know
        the current state at each bar, not when it changed.
        """
        signal_type = config.get('signal_type', 'threshold')
        threshold = config.get('threshold', 0.0)
        
        state = np.zeros_like(data)
        
        if signal_type == 'threshold':
            # Threshold indicators are typically non-directional filters.
            # Above threshold = valid (+1), below = neutral (0).
            state[data > threshold] = 1
            state[data <= threshold] = 0
            
        elif signal_type == 'cross_zero':
            # Current position relative to zero
            state[data > threshold] = 1
            state[data < -threshold] = -1
            
        elif signal_type == 'cross_level':
            # Current position relative to level (e.g., RSI 50)
            state[data > threshold] = 1  # Bullish
            state[data < threshold] = -1  # Bearish
            
        return state

    def _generate_param_sets(self, param_ranges: Dict) -> List[Dict]:
        if not param_ranges:
            return [{}]
        
        param_sets = []
        keys = list(param_ranges.keys())
        
        if len(keys) == 1:
            key = keys[0]
            range_def = param_ranges[key]
            if isinstance(range_def, list) and len(range_def) == 3:
                min_val, max_val, step = range_def
                for val in range(min_val, max_val + 1, step):
                    param_sets.append({key: val})
            return param_sets
        
        return [{}]
    
    def _score_signals(self, signals: np.ndarray, close: np.ndarray, 
                      high: np.ndarray, low: np.ndarray, forward_bars: int) -> Dict:
        """Score signals via 14-bar forward-looking analysis"""
        scores = []
        
        for i in range(len(signals) - forward_bars):
            if signals[i] == 0:
                continue
            
            direction = signals[i]
            future_close = close[i+1:i+1+forward_bars]
            future_high = high[i+1:i+1+forward_bars]
            future_low = low[i+1:i+1+forward_bars]
            entry_price = close[i]
            
            if direction == 1:  # Long
                max_favorable = np.max(future_high) - entry_price
                max_adverse = entry_price - np.min(future_low)
                duration = sum(1 for c in future_close if c > entry_price)
            else:  # Short
                max_favorable = entry_price - np.min(future_low)
                max_adverse = np.max(future_high) - entry_price
                duration = sum(1 for c in future_close if c < entry_price)
            
            magnitude_pct = ((max_favorable - max_adverse) / entry_price) * 100
            duration_score = duration / forward_bars
            signal_score = magnitude_pct * (1 + duration_score)
            
            scores.append({
                'signal_score': signal_score,
                'magnitude_pct': magnitude_pct,
                'duration_score': duration_score
            })
        
        if not scores:
            return {'signal_count': 0, 'average_score': 0, 'favorable_rate': 0, 'avg_duration': 0, 'avg_magnitude': 0,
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

        avg_score = np.mean([s['signal_score'] for s in scores])
        favorable_rate = sum(1 for s in scores if s['signal_score'] > 0) / len(scores)

        # Signal-weighted scores (favor indicators with more signals)
        signal_weighted_score = avg_score * np.log10(len(scores) + 1)
        opportunity_score = favorable_rate * len(scores)
        total_score = avg_score * len(scores)

        return {
            'signal_count': len(scores),
            'average_score': avg_score,
            'favorable_rate': favorable_rate,
            'avg_duration': np.mean([s['duration_score'] for s in scores]),
            'avg_magnitude': np.mean([s['magnitude_pct'] for s in scores]),
            'signal_weighted_score': signal_weighted_score,
            'opportunity_score': opportunity_score,
            'total_score': total_score,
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
    
    parser = argparse.ArgumentParser(description='Run Stage 2: Confirmation Analysis')
    parser.add_argument('--config', type=str, default='confirmation_analyzer',
                        help='Config name without .json')
    parser.add_argument('--trigger-results', type=str, help='Path to Stage 1 trigger results')
    args = parser.parse_args()
    
    if Path(args.config).exists():
        config_path = Path(args.config)
    else:
        config_path = Path(__file__).parent / "config" / f"{args.config}.json"
    
    if not config_path.exists():
        print(f"Config not found: {config_path}")
        sys.exit(1)
    
    analyzer = ConfirmationAnalyzer(config_path=str(config_path), trigger_results_path=args.trigger_results)
    analyzer.run()
