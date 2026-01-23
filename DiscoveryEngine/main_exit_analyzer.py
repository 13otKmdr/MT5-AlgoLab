"""
Stage 5: Exit Discovery Analyzer
Finds the best exit indicator given the full 4-component entry system from Stages 1-4.

Method (Simplified Flip-Check):
1. Load Stage 4 results (trigger + confirmation + baseline + volume)
2. Generate entry signals from all 4 components
3. For each exit indicator:
   - When entry fires, track until exit indicator flips
   - Measure: pips from entry price to flip price
   - Check: did price hit -3% adverse before the flip?
4. Score exits by: total pips, win rate (flip before -3% hit)
5. ALWAYS save 1 result per symbol (best exit by total pips)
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

from bridge.mt5_client import MT5Client

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ExitAnalyzer")


class ExitAnalyzer:
    """Analyzes exit quality via simplified flip-check method"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "exit_analyzer.json")
        
        self.config = self._load_config(config_path)
        self.client = MT5Client()
        
        # Load Stage 4 results
        stage4_file = self.config.get('volume_results_file', 'volume_analysis_H1.json')
        stage4_path = str(Path(__file__).parent / "database" / stage4_file)
        self.stage4_results = self._load_stage4_results(stage4_path)
        
        # Config
        self.max_bars = self.config.get('max_bars_to_exit', 50)
        self.adverse_threshold = self.config.get('adverse_threshold_pct', 3.0)  # -3%
        
        # Output
        output_filename = self.config.get('output_file', 'exit_analysis.json')
        self.output_path = Path(__file__).parent / "database" / output_filename
        self.results = []
    
    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            return json.load(f)
    
    def _load_stage4_results(self, path: str) -> Dict:
        with open(path, 'r') as f:
            all_results = json.load(f)
        best = {}
        for r in all_results:
            sym = r['symbol']
            if sym not in best or r['score']['average_score'] > best[sym]['score']['average_score']:
                best[sym] = r
        logger.info(f"Loaded {len(best)} results from Stage 4")
        return best
    
    def run(self):
        logger.info("=" * 60)
        logger.info("Stage 5: Exit Discovery Analyzer (Flip-Check Method)")
        logger.info("=" * 60)
        
        if not self.client.connect():
            logger.error("Failed to connect to MT5")
            return
        
        try:
            settings = self.config['symbol_settings']
            symbols = settings['symbols']
            timeframe = settings['timeframe']
            count = settings['data_count']
            exits = self.config['exits']
            
            logger.info(f"Testing {len(exits)} exit indicators on {len(symbols)} symbols")
            logger.info(f"Max bars to exit: {self.max_bars}, Adverse threshold: -{self.adverse_threshold}%")
            
            for symbol in symbols:
                if symbol not in self.stage4_results:
                    logger.warning(f"[{symbol}] No Stage 4 result, skipping")
                    continue
                logger.info(f"\n[{symbol}] Analyzing...")
                self._analyze_symbol(symbol, timeframe, count, exits)
                
        except Exception as e:
            logger.error(f"Error: {e}", exc_info=True)
        finally:
            self.client.disconnect()
            self._save_results()
            logger.info(f"Complete. {len(self.results)} results saved.")
    
    def _analyze_symbol(self, symbol, timeframe, count, exits):
        s4 = self.stage4_results[symbol]
        trigger = s4['trigger']
        confirmation = s4['confirmation']
        baseline = s4['baseline']
        volume = s4['volume']
        
        price_data = self.client.get_price_data(symbol, timeframe, count)
        if price_data is None:
            return
        
        close = price_data['close'].values
        high = price_data['high'].values
        low = price_data['low'].values
        
        # Build entry signals from all 4 components
        entry_signals = self._build_entry_signals(symbol, timeframe, count, close, trigger, confirmation, baseline, volume)
        entry_count = np.count_nonzero(entry_signals)
        logger.info(f"  Entry signals: {entry_count}")
        
        if entry_count == 0:
            # Fallback
            self.results.append({
                'symbol': symbol, 'timeframe': timeframe,
                'trigger': trigger, 'confirmation': confirmation, 'baseline': baseline, 'volume': volume,
                'exit': {'name': 'NONE', 'params': {}},
                'total_pips': 0, 'win_rate': 0, 'avg_pips': 0, 'trade_count': 0,
                'timestamp': datetime.now().isoformat()
            })
            return
        
        best_result = None
        best_pips = float('-inf')
        
        for exit_config in exits:
            exit_name = exit_config['name']
            param_sets = self._generate_params(exit_config.get('param_ranges', {}))
            
            for params in param_sets:
                try:
                    exit_data = self.client.get_indicator_data(symbol, timeframe, exit_name, params, count)
                    if exit_data is None:
                        continue
                    
                    # Run flip-check simulation
                    trades = self._simulate_trades(entry_signals, exit_data, close, high, low)
                    
                    if not trades:
                        continue
                    
                    total_pips = sum(t['pips'] for t in trades)
                    win_count = sum(1 for t in trades if t['pips'] > 0)
                    win_rate = win_count / len(trades) if trades else 0
                    avg_pips = total_pips / len(trades) if trades else 0
                    
                    result = {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'trigger': trigger,
                        'confirmation': confirmation,
                        'baseline': baseline,
                        'volume': volume,
                        'exit': {'name': exit_name, 'params': params},
                        'total_pips': total_pips,
                        'win_rate': win_rate,
                        'avg_pips': avg_pips,
                        'trade_count': len(trades),
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    if total_pips > best_pips:
                        best_pips = total_pips
                        best_result = result
                    
                    logger.info(f"    {exit_name} {params}: {len(trades)} trades, {total_pips:.4f} pips, WR: {win_rate:.1%}")
                    
                except Exception as e:
                    logger.error(f"    Error: {e}")
        
        if best_result:
            self.results.append(best_result)
            logger.info(f"  BEST: {best_result['exit']['name']} - {best_result['total_pips']:.4f} pips")
        else:
            # Fallback
            self.results.append({
                'symbol': symbol, 'timeframe': timeframe,
                'trigger': trigger, 'confirmation': confirmation, 'baseline': baseline, 'volume': volume,
                'exit': {'name': 'NONE', 'params': {}},
                'total_pips': 0, 'win_rate': 0, 'avg_pips': 0, 'trade_count': 0,
                'timestamp': datetime.now().isoformat()
            })
    
    def _build_entry_signals(self, symbol, timeframe, count, close, trigger, confirmation, baseline, volume):
        """Rebuild entry signals from all 4 Stage 4 components"""
        # Get trigger signals
        trig_data = self.client.get_indicator_data(symbol, timeframe, trigger['name'], trigger['params'], count)
        if trig_data is None:
            return np.zeros(len(close))
        trig_signals = self._detect_crossover(trig_data)
        
        # Get confirmation state
        conf_data = self.client.get_indicator_data(symbol, timeframe, confirmation['name'], confirmation['params'], count)
        if conf_data is None:
            return np.zeros(len(close))
        conf_state = self._get_state(conf_data, confirmation.get('config', {}))
        
        # Combine trigger + confirmation
        signals = np.zeros_like(trig_signals)
        for i in range(len(trig_signals)):
            if trig_signals[i] != 0 and trig_signals[i] == conf_state[i]:
                signals[i] = trig_signals[i]
        
        # Apply baseline filter
        if baseline['name'] != 'NONE':
            bl_data = self.client.get_indicator_data(symbol, timeframe, baseline['name'], baseline['params'], count)
            if bl_data is not None:
                for i in range(len(signals)):
                    if signals[i] == 1 and close[i] <= bl_data[i]:
                        signals[i] = 0
                    elif signals[i] == -1 and close[i] >= bl_data[i]:
                        signals[i] = 0
        
        # Apply volume filter
        if volume['name'] != 'NONE':
            vol_data = self.client.get_indicator_data(symbol, timeframe, volume['name'], volume['params'], count)
            vol_threshold = volume.get('threshold', 0)
            if vol_data is not None:
                for i in range(len(signals)):
                    if signals[i] != 0 and abs(vol_data[i]) <= vol_threshold:
                        signals[i] = 0
        
        return signals
    
    def _simulate_trades(self, entry_signals, exit_data, close, high, low):
        """
        Simplified flip-check simulation:
        - When entry fires, track until exit indicator flips
        - Check if -3% adverse was hit before flip
        - Record pips at flip
        """
        trades = []
        i = 0
        
        while i < len(entry_signals) - self.max_bars:
            if entry_signals[i] == 0:
                i += 1
                continue
            
            direction = entry_signals[i]  # 1 = long, -1 = short
            entry_price = close[i]
            adverse_limit = entry_price * (1 - self.adverse_threshold / 100) if direction == 1 else entry_price * (1 + self.adverse_threshold / 100)
            
            # Track until exit flips or max bars
            exit_price = None
            adverse_hit = False
            
            for j in range(i + 1, min(i + self.max_bars + 1, len(close))):
                # Check adverse excursion
                if direction == 1 and low[j] <= adverse_limit:
                    adverse_hit = True
                elif direction == -1 and high[j] >= adverse_limit:
                    adverse_hit = True
                
                # Check exit flip
                # Exit flips when it crosses zero opposite to trade direction
                if direction == 1 and exit_data[j] < 0 and exit_data[j-1] >= 0:
                    exit_price = close[j]
                    break
                elif direction == -1 and exit_data[j] > 0 and exit_data[j-1] <= 0:
                    exit_price = close[j]
                    break
            
            # If no flip, exit at max bars
            if exit_price is None:
                exit_price = close[min(i + self.max_bars, len(close) - 1)]
            
            # Calculate pips
            pips = (exit_price - entry_price) * direction
            
            trades.append({
                'entry_idx': i,
                'entry_price': entry_price,
                'exit_price': exit_price,
                'direction': direction,
                'pips': pips,
                'adverse_hit': adverse_hit
            })
            
            # Move past this trade
            i += 1
        
        return trades
    
    def _detect_crossover(self, data):
        signals = np.zeros_like(data)
        for i in range(1, len(data)):
            if data[i-1] <= 0 and data[i] > 0: signals[i] = 1
            elif data[i-1] >= 0 and data[i] < 0: signals[i] = -1
        return signals

    def _get_state(self, data, config):
        threshold = config.get('threshold', 0.0)
        state = np.zeros_like(data)
        state[data > threshold] = 1
        state[data < -threshold if config.get('signal_type') == 'cross_zero' else data < threshold] = -1
        return state

    def _generate_params(self, ranges):
        if not ranges: return [{}]
        sets = []
        for key, r in ranges.items():
            if isinstance(r, list) and len(r) == 3:
                for v in range(r[0], r[1]+1, r[2]): sets.append({key: v})
        return sets if sets else [{}]

    def _save_results(self):
        with open(self.output_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='exit_analyzer_H1')
    args = parser.parse_args()
    config_path = Path(__file__).parent / "config" / f"{args.config}.json"
    ExitAnalyzer(str(config_path)).run()
