"""
Forward-Looking Trigger Analyzer
Tests ALL indicators with parameter ranges to find the best entry signals.

Scoring Method:
- When a signal triggers, analyze the NEXT 14 candles
- Score based on: direction alignment, duration, magnitude
- No exit simulation - purely forward-looking signal quality
"""
import json
import logging
import numpy as np
import pandas as pd
import itertools
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from DiscoveryEngine.utils.timeframe_scaling import apply_timeframe_scaling

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("TriggerAnalyzer")


class TriggerAnalyzer:
    """Analyzes trigger quality via forward-looking candle analysis"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "trigger_analyzer.json")
        
        self.config = self._load_config(config_path)
        self.client = MT5Client()
        
        # Output
        output_filename = self.config.get('output_file', 'trigger_analysis.json')
        self.output_path = Path(__file__).parent / "database" / output_filename
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.results = []
    
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            config = json.load(f)
        # Apply automatic timeframe scaling (H1 base -> target timeframe)
        return apply_timeframe_scaling(config)
    
    def run(self):
        logger.info("=" * 60)
        logger.info("Starting Forward-Looking Trigger Analyzer")
        logger.info("=" * 60)
        
        logger.info("Connecting to MT5...")
        if not self.client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        logger.info("MT5 connected successfully")
        
        try:
            logger.info("Loading configuration...")
            settings = self.config['symbol_settings']
            symbols = settings['symbols']
            timeframe = settings['timeframe']
            count = settings['data_count']
            forward_bars = settings.get('forward_bars', 14)
            
            indicators = self.config['indicators']
            
            logger.info(f"Testing {len(indicators)} indicators on {len(symbols)} symbols")
            logger.info(f"Timeframe: {timeframe}, Forward bars: {forward_bars}")
            logger.info("-" * 60)
            
            for symbol in symbols:
                logger.info(f"\n[{symbol}] Starting analysis...")
                self._analyze_symbol(symbol, timeframe, count, forward_bars, indicators)
            
        except Exception as e:
            logger.error(f"Error during analysis: {e}", exc_info=True)
        finally:
            self.client.disconnect()
            
            # Always save results (even if empty)
            self._save_results()
            
            logger.info("=" * 60)
            logger.info(f"Analysis complete. Total results: {len(self.results)}")
            if self.results:
                logger.info(f"Results saved to {self.output_path}")
            logger.info("=" * 60)
    
    def _analyze_symbol(self, symbol: str, timeframe: str, count: int, forward_bars: int, indicators: List[Dict]):
        # Get price data (extend with historical data if configured)
        use_historical = self.config.get('symbol_settings', {}).get('use_historical_data', True)
        price_data = self.client.get_price_data(symbol, timeframe, count, extend_with_historical=use_historical)
        if price_data is None:
            logger.warning(f"  Could not fetch price data for {symbol}")
            return

        close = price_data['close'].values
        high = price_data['high'].values
        low = price_data['low'].values
        
        # Use actual bar count for indicator calculations
        actual_bar_count = len(close)

        data_source = "MT5 + Historical" if use_historical else "MT5 only"
        logger.info(f"  Loaded {actual_bar_count} bars of price data ({data_source})")
        
        symbol_results = []
        
        for indicator_config in indicators:
            # 1. Skip non-dict items (legacy comments as strings)
            if not isinstance(indicator_config, dict):
                continue
                
            # 2. Skip explicit comments
            if indicator_config.get('type') == 'comment':
                continue
                
            # 3. Check enabled flag (default True)
            enabled = indicator_config.get('enabled', True)
            if isinstance(enabled, str):
                enabled = enabled.lower() == 'true'
            
            if not enabled:
                continue

            ind_name = indicator_config['name']
            param_ranges = indicator_config.get('param_ranges', {})
            
            logger.info(f"  Testing {ind_name}...")
            
            # Generate parameter combinations
            param_sets = self._generate_param_sets(param_ranges)
            
            if not param_sets:
                logger.warning(f"    No param sets generated for {ind_name}")
                continue
            
            logger.info(f"    Testing {len(param_sets)} parameter combinations")
            
            for params in param_sets:
                try:
                    # Get indicator data - use actual bar count from price data
                    ind_data = self.client.get_indicator_data(
                        symbol, timeframe, ind_name, params, actual_bar_count,
                        extend_with_historical=use_historical
                    )
                    
                    if ind_data is None:
                        logger.warning(f"      Params {params}: Failed to fetch indicator data")
                        continue
                    
                    # Detect signals
                    signals = self._detect_signals(ind_data, indicator_config)
                   
                    if signals is None or np.count_nonzero(signals) == 0:
                        logger.info(f"      Params {params}: No signals detected")
                        continue
                    
                    logger.info(f"      Params {params}: {np.count_nonzero(signals)} signals detected")
                    
                    # Score signals
                    score = self._score_signals(signals, close, high, low, forward_bars)
                    
                    if score['signal_count'] > 0:
                        logger.info(f"      Score: {score['average_score']:.3f} (WR: {score['win_rate']:.1%})")
                        result = {
                            'symbol': symbol,
                            'timeframe': timeframe,
                            'indicator': ind_name,
                            'params': params,
                            'score': score,
                            'timestamp': datetime.now().isoformat()
                        }
                        symbol_results.append(result)
                except Exception as e:
                    logger.error(f"      Error testing {ind_name} with params {params}: {e}")
                    continue
        
        # Apply minimum signal filter (default: 5% of total bars)
        min_signal_pct = self.config.get('min_signal_pct', 0.05)
        min_signals = int(len(close) * min_signal_pct)
        
        before_filter = len(symbol_results)
        symbol_results = [r for r in symbol_results if r['score']['signal_count'] >= min_signals]
        after_filter = len(symbol_results)
        
        if before_filter > after_filter:
            logger.info(f"  Filtered: {before_filter - after_filter} results dropped (min {min_signals} signals required, {min_signal_pct:.0%} of {len(close)} bars)")
        
        # Keep top N per symbol (or all if top_n <= 0)
        if symbol_results:
            # Get ranking method from config (default: trend_score for trend strategies)
            ranking_method = self.config.get('ranking_method', 'trend_score')
            valid_methods = ['average_score', 'signal_weighted_score', 'opportunity_score', 
                           'total_score', 'positive_signal_count', 'trend_score']
            if ranking_method not in valid_methods:
                ranking_method = 'trend_score'

            symbol_results.sort(key=lambda x: x['score'].get(ranking_method, x['score']['average_score']), reverse=True)

            top_n = self.config.get('top_n_per_symbol', 0)
            if top_n <= 0:
                self.results.extend(symbol_results)
            else:
                self.results.extend(symbol_results[:top_n])

            logger.info(f"  Found {len(symbol_results)} valid configurations (ranked by {ranking_method})")
            logger.info(f"  Top {ranking_method}: {symbol_results[0]['score'].get(ranking_method, 0):.3f} ({symbol_results[0]['indicator']} - {symbol_results[0]['params']})")
        else:
            logger.warning(f"  No valid results found for {symbol}")
    
    def _generate_param_sets(self, param_ranges: Dict) -> List[Dict]:
        """Generate all parameter combinations from ranges"""
        if not param_ranges:
            return [{}]

        # Build value lists for each parameter
        param_names = []
        param_values = []

        for param_name, range_def in param_ranges.items():
            if isinstance(range_def, list) and len(range_def) == 3:
                min_val, max_val, step = range_def
                # Heuristic: if step is reasonable for the range, treat as [start, end, step]
                # Otherwise, treat as direct value list
                if step > 0 and (step <= (max_val - min_val) or min_val == max_val):
                    # Range format: [start, end, step]
                    values = list(range(min_val, max_val + 1, step))
                    param_names.append(param_name)
                    param_values.append(values)
                else:
                    # Direct list (step too large or invalid)
                    param_names.append(param_name)
                    param_values.append(range_def)
            elif isinstance(range_def, list):
                # Direct list of values (e.g., [7, 14, 21] or [3, 5])
                param_names.append(param_name)
                param_values.append(range_def)

        if not param_names:
            return [{}]

        # Use itertools.product to generate all combinations
        param_sets = []
        for combo in itertools.product(*param_values):
            param_dict = dict(zip(param_names, combo))
            param_sets.append(param_dict)

        return param_sets
    
    def _detect_signals(self, data: np.ndarray, config: Dict) -> np.ndarray:
        """Detect long/short signals from indicator data"""
        signal_type = config.get('signal_type', 'cross_zero')
        threshold = config.get('threshold', 0.0)
        
        signals = np.zeros_like(data)
        
        if signal_type == 'cross_zero':
            # 1 = long, -1 = short, 0 = none
            for i in range(1, len(data)):
                if data[i-1] <= threshold and data[i] > threshold:
                    signals[i] = 1  # cross above
                elif data[i-1] >= -threshold and data[i] < -threshold:
                    signals[i] = -1  # cross below
        
        elif signal_type == 'cross_level':
            for i in range(1, len(data)):
                if data[i-1] < threshold and data[i] >= threshold:
                    signals[i] = 1
                elif data[i-1] > threshold and data[i] <= threshold:
                    signals[i] = -1
        
        return signals
    
    def _score_signals(self, signals: np.ndarray, close: np.ndarray, 
                      high: np.ndarray, low: np.ndarray, forward_bars: int) -> Dict:
        """
        Score each signal based on forward-looking candle movement
        
        Returns:
            {
                'signal_count': int,
                'average_score': float,
                'win_rate': float,
                'avg_duration': float,
                'avg_magnitude': float
            }
        """
        # Guard against invalid forward_bars or empty arrays
        if forward_bars <= 0 or len(signals) == 0:
            return {
                'signal_count': 0,
                'average_score': 0,
                'win_rate': 0.0,
                'avg_duration': 0.0,
                'avg_magnitude': 0.0,
                'signal_weighted_score': 0.0,
                'opportunity_score': 0.0,
                'total_score': 0.0,
                'positive_signal_count': 0,
                'trend_score': 0.0
            }

        scores = []
        
        for i in range(len(signals) - forward_bars):
            if signals[i] == 0:
                continue
            
            direction = signals[i]  # 1 = long, -1 = short
            
            # Analyze next forward_bars candles
            future_close = close[i+1:i+1+forward_bars]
            future_high = high[i+1:i+1+forward_bars]
            future_low = low[i+1:i+1+forward_bars]
            entry_price = close[i]
            
            # Calculate metrics
            if direction == 1:  # Long signal
                # How far did it go up?
                max_favorable = np.max(future_high) - entry_price
                max_adverse = entry_price - np.min(future_low)
                
                # How long did it stay positive?
                duration = 0
                for j in range(len(future_close)):
                    if future_close[j] > entry_price:
                        duration += 1
                    else:
                        break
                
            else:  # Short signal
                max_favorable = entry_price - np.min(future_low)
                max_adverse = np.max(future_high) - entry_price
                
                duration = 0
                for j in range(len(future_close)):
                    if future_close[j] < entry_price:
                        duration += 1
                    else:
                        break
            
            # Score calculation
            # Positive if favorable > adverse, negative otherwise
            magnitude = max_favorable - max_adverse
            
            # Normalize by entry price (to make comparable across symbols)
            magnitude_pct = (magnitude / entry_price) * 100
            
            # Duration score (0-1, based on how many bars it held)
            duration_score = duration / forward_bars
            
            # Combined score
            signal_score = magnitude_pct * (1 + duration_score)
            
            scores.append({
                'signal_score': signal_score,
                'magnitude_pct': magnitude_pct,
                'duration_score': duration_score,
                'favorable': max_favorable / entry_price * 100,
                'adverse': max_adverse / entry_price * 100
            })
        
        if not scores:
            return {
                'signal_count': 0,
                'average_score': 0,
                'win_rate': 0.0,
                'avg_duration': 0.0,
                'avg_magnitude': 0.0,
                'signal_weighted_score': 0.0,
                'opportunity_score': 0.0,
                'total_score': 0.0,
                'positive_signal_count': 0,
                'trend_score': 0.0
            }
        
        # Aggregate
        avg_score = np.mean([s['signal_score'] for s in scores])
        win_rate = sum(1 for s in scores if s['signal_score'] > 0) / len(scores)
        avg_duration = np.mean([s['duration_score'] for s in scores])
        avg_magnitude = np.mean([s['magnitude_pct'] for s in scores])
        
        # Signal-weighted scores (favor indicators with more signals)
        # log-weighted: balanced approach - rewards more signals but not linearly
        signal_weighted_score = avg_score * np.log10(len(scores) + 1)
        # opportunity_score: win_rate * signal_count - pure opportunity metric
        opportunity_score = win_rate * len(scores)
        # total_score: average_score * signal_count - total expected value
        total_score = avg_score * len(scores)
        # positive_signal_count: number of signals with positive outcomes (trend strategy priority)
        positive_signal_count = sum(1 for s in scores if s['signal_score'] > 0)
        # trend_score: positive_signal_count * avg_magnitude - prioritizes signal volume with positive outcomes
        trend_score = positive_signal_count * max(avg_magnitude, 0.01)

        return {
            'signal_count': len(scores),
            'average_score': avg_score,
            'win_rate': win_rate,
            'avg_duration': avg_duration,
            'avg_magnitude': avg_magnitude,
            'signal_weighted_score': signal_weighted_score,
            'opportunity_score': opportunity_score,
            'total_score': total_score,
            'positive_signal_count': positive_signal_count,
            'trend_score': trend_score
        }
    
    def _save_results(self):
        with open(self.output_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Forward-Looking Trigger Analysis')
    parser.add_argument('--config', type=str, default='trigger_analyzer',
                        help='Config name without .json')
    args = parser.parse_args()
    
    if Path(args.config).exists():
        config_path = Path(args.config)
    else:
        config_path = Path(__file__).parent / "config" / f"{args.config}.json"
    
    if not config_path.exists():
        print(f"Config not found: {config_path}")
        sys.exit(1)
    
    analyzer = TriggerAnalyzer(config_path=str(config_path))
    analyzer.run()
