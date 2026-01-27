"""
Stage 5: Exit Discovery Analyzer
Finds the best exit indicator given trigger + confirmation + baseline + volume from Stages 1-4.

Method:
- Load Stage 4 results (best volume combo per symbol)
- For each exit indicator configuration:
  - Simulate trades with full NNFX entry logic
  - Exit when indicator flips opposite OR SL/TP hit
  - Score based on trade performance (profit factor, win rate, etc.)
- Save best exit for each symbol
"""
import json
import logging
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "execution"))

from DiscoveryEngine.bridge.mt5_client import MT5Client
from DiscoveryEngine.utils.timeframe_scaling import apply_timeframe_scaling
from indicators_library import IndicatorLibrary

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ExitAnalyzer")


class ExitAnalyzer:
    """Analyzes exit indicator quality via trade simulation"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path(__file__).parent / "config" / "exit_analyzer_H1.json")

        self.config = self._load_config(config_path)
        self.client = MT5Client()

        # Load Stage 4 results
        stage4_file = self.config.get('volume_results_file', 'volume_analysis_H1.json')
        stage4_path = str(Path(__file__).parent / "database" / stage4_file)
        self.stage4_results = self._load_stage4_results(stage4_path)

        # Output
        output_filename = self.config.get('output_file', 'nnfx_candidates.json')
        self.output_path = Path(__file__).parent / "database" / output_filename
        self.results = []

        # Risk settings
        self.atr_period = self.config.get('risk_management', {}).get('atr_period', 14)
        self.sl_mult = self.config.get('risk_management', {}).get('sl_multiplier', 1.5)
        self.tp_mult = self.config.get('risk_management', {}).get('tp_multiplier', 1.0)
        self.max_hold = self.config.get('risk_management', {}).get('max_hold_candles', 50)

    def _load_config(self, path: str) -> Dict:
        with open(path, 'r') as f:
            config = json.load(f)
        # Apply automatic timeframe scaling (H1 base -> target timeframe)
        return apply_timeframe_scaling(config)

    def _load_stage4_results(self, path: str) -> Dict:
        """Load best volume combo per symbol from Stage 4"""
        with open(path, 'r') as f:
            all_results = json.load(f)

        # Group by symbol and select best by average_score
        by_symbol = {}
        for r in all_results:
            sym = r['symbol']
            if sym not in by_symbol:
                by_symbol[sym] = []
            by_symbol[sym].append(r)

        best = {}
        for sym, results in by_symbol.items():
            results.sort(key=lambda x: x['score']['average_score'], reverse=True)
            best[sym] = results[0]

        logger.info(f"Loaded {len(best)} results from Stage 4")
        return best

    def run(self):
        logger.info("=" * 60)
        logger.info("Stage 5: Exit Discovery Analyzer")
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

            for symbol in symbols:
                if symbol not in self.stage4_results:
                    logger.warning(f"[{symbol}] No Stage 4 result, skipping")
                    continue
                logger.info(f"\n[{symbol}] Analyzing exits...")
                self._analyze_symbol(symbol, timeframe, count, exits)

        except Exception as e:
            logger.error(f"Error: {e}", exc_info=True)
        finally:
            self.client.disconnect()
            self._save_results()
            logger.info(f"Complete. {len(self.results)} candidates saved.")

    def _analyze_symbol(self, symbol: str, timeframe: str, count: int, exits: List[Dict]):
        s4 = self.stage4_results[symbol]
        trigger = s4['trigger']
        confirmation = s4['confirmation']
        baseline = s4['baseline']
        volume = s4['volume']

        # Get price data
        price_data = self.client.get_price_data(symbol, timeframe, count)
        if price_data is None:
            return

        close = price_data['close'].values
        high = price_data['high'].values
        low = price_data['low'].values

        # Calculate ATR for SL/TP
        lib = IndicatorLibrary
        atr = lib.atr(high, low, close, self.atr_period)

        # Generate entry signals (full NNFX logic)
        entry_signals = self._generate_entry_signals(
            symbol, timeframe, count, trigger, confirmation, baseline, volume, close
        )

        entry_count = np.count_nonzero(entry_signals)
        logger.info(f"  Entry signals: {entry_count}")

        if entry_count == 0:
            # No entries, save with default exit
            self._save_fallback_result(symbol, timeframe, s4)
            return

        # Test each exit indicator
        symbol_results = []

        for exit_cfg in exits:
            exit_name = exit_cfg['name']
            param_sets = self._generate_params(exit_cfg.get('param_ranges', {}), exit_cfg.get('params', {}))

            for params in param_sets:
                try:
                    # Get exit indicator data
                    exit_data = self._get_exit_data(symbol, timeframe, exit_name, params, count, close, high, low)
                    if exit_data is None:
                        continue

                    # Simulate trades
                    trades = self._simulate_trades(
                        entry_signals, exit_data, close, high, low, atr
                    )

                    if len(trades) < 5:  # Need minimum trades for valid stats
                        continue

                    # Calculate metrics
                    metrics = self._calculate_metrics(trades)

                    result = {
                        'symbol': symbol,
                        'timeframe': timeframe,
                        'trigger': trigger,
                        'confirmation': confirmation,
                        'baseline': baseline,
                        'volume': volume,
                        'exit': {'name': exit_name, 'params': params, 'signal_type': 'cross_zero'},
                        'metrics': metrics,
                        'trade_count': len(trades),
                        'timestamp': datetime.now().isoformat()
                    }

                    symbol_results.append(result)

                    if metrics['profit_factor'] > 1.0:
                        logger.info(f"    {exit_name} {params}: {len(trades)} trades, "
                                  f"WR: {metrics['win_rate']:.1%}, PF: {metrics['profit_factor']:.2f}")

                except Exception as e:
                    logger.debug(f"    Error with {exit_name}: {e}")

        # Save best result for this symbol
        if symbol_results:
            # Rank by composite score: win_rate * profit_factor
            symbol_results.sort(
                key=lambda x: x['metrics']['win_rate'] * x['metrics']['profit_factor'],
                reverse=True
            )
            best = symbol_results[0]
            self.results.append(best)
            logger.info(f"  BEST: {best['exit']['name']} {best['exit']['params']} - "
                       f"WR: {best['metrics']['win_rate']:.1%}, PF: {best['metrics']['profit_factor']:.2f}")
        else:
            self._save_fallback_result(symbol, timeframe, s4)

    def _generate_entry_signals(self, symbol, timeframe, count, trigger, confirmation, baseline, volume, close):
        """Generate entry signals using full NNFX logic"""
        signals = np.zeros(len(close))

        # Get indicator data
        trig_data = self.client.get_indicator_data(symbol, timeframe, trigger['name'], trigger['params'], count)
        conf_data = self.client.get_indicator_data(symbol, timeframe, confirmation['name'], confirmation['params'], count)

        if trig_data is None or conf_data is None:
            return signals

        # Trigger crossover detection
        trig_signals = self._detect_crossover(trig_data)

        # Confirmation state
        conf_cfg = confirmation.get('config', confirmation)
        conf_state = self._get_state(conf_data, conf_cfg)

        # Baseline filter
        bl_data = None
        if baseline['name'] != 'NONE':
            bl_data = self.client.get_indicator_data(symbol, timeframe, baseline['name'], baseline['params'], count)

        # Volume filter
        vol_data = None
        vol_threshold = volume.get('threshold', 0)
        if volume['name'] != 'NONE':
            vol_data = self.client.get_indicator_data(symbol, timeframe, volume['name'], volume['params'], count)

        # Combine signals
        for i in range(1, len(close)):
            if trig_signals[i] == 0:
                continue

            direction = trig_signals[i]

            # Check confirmation
            if conf_state[i] != direction:
                continue

            # Check baseline
            if bl_data is not None:
                if direction == 1 and close[i] <= bl_data[i]:
                    continue
                if direction == -1 and close[i] >= bl_data[i]:
                    continue

            # Check volume
            if vol_data is not None and abs(vol_data[i]) <= vol_threshold:
                continue

            signals[i] = direction

        return signals

    def _get_exit_data(self, symbol, timeframe, exit_name, params, count, close, high, low):
        """Get exit indicator data, trying MT5 first then Python library"""
        # Try MT5 first
        data = self.client.get_indicator_data(symbol, timeframe, exit_name, params, count)
        if data is not None:
            return data

        # Fallback to Python library
        lib = IndicatorLibrary
        name_upper = exit_name.upper()
        period = params.get('period', params.get('k_period', 14))

        try:
            if name_upper == 'TRIX':
                return lib.trix(close, period)
            elif name_upper == 'RSI':
                return lib.rsi(close, period) - 50  # Center around 0
            elif name_upper == 'CCI':
                return lib.cci(high, low, close, period)
            elif name_upper == 'MOMENTUM':
                return lib.momentum(close, period)
            elif name_upper == 'ROC':
                return lib.roc(close, period)
            elif name_upper in ['WILLIAMSR', 'WILLIAMS_R']:
                return lib.williams_r(high, low, close, period) + 50  # Center around 0
            elif name_upper == 'STOCHASTIC':
                return lib.stochastic(high, low, close, period) - 50
            elif name_upper in ['AWESOMEOSCILLATOR', 'AO']:
                return lib.awesome_oscillator(high, low)
            elif name_upper == 'AROON':
                return lib.aroon(high, low, period)
            elif name_upper in ['FISHERTRANSFORM', 'FISHER']:
                return lib.fisher_transform(high, low, period)
            elif name_upper in ['IMPULSEMACD', 'MACD']:
                fast = params.get('fast', 12)
                slow = params.get('slow', 26)
                signal = params.get('signal', 9)
                return lib.impulse_macd(close, fast, slow, signal)
        except Exception as e:
            logger.debug(f"Python fallback failed for {exit_name}: {e}")

        return None

    def _simulate_trades(self, entry_signals, exit_data, close, high, low, atr) -> List[Dict]:
        """Simulate trades and return list of trade results"""
        trades = []
        in_trade = False
        entry_idx = 0
        entry_price = 0
        direction = 0
        sl = 0
        tp = 0

        for i in range(len(close)):
            if in_trade:
                # Check exit conditions
                exit_triggered = False
                exit_price = 0
                exit_reason = ""

                # 1. Max hold
                if i - entry_idx >= self.max_hold:
                    exit_triggered = True
                    exit_price = close[i]
                    exit_reason = "max_hold"

                # 2. Stop loss
                elif direction == 1 and low[i] <= sl:
                    exit_triggered = True
                    exit_price = sl
                    exit_reason = "stop_loss"
                elif direction == -1 and high[i] >= sl:
                    exit_triggered = True
                    exit_price = sl
                    exit_reason = "stop_loss"

                # 3. Take profit
                elif direction == 1 and high[i] >= tp:
                    exit_triggered = True
                    exit_price = tp
                    exit_reason = "take_profit"
                elif direction == -1 and low[i] <= tp:
                    exit_triggered = True
                    exit_price = tp
                    exit_reason = "take_profit"

                # 4. Exit indicator flip
                elif exit_data[i] is not None:
                    if direction == 1 and exit_data[i] < 0:
                        exit_triggered = True
                        exit_price = close[i]
                        exit_reason = "exit_signal"
                    elif direction == -1 and exit_data[i] > 0:
                        exit_triggered = True
                        exit_price = close[i]
                        exit_reason = "exit_signal"

                if exit_triggered:
                    pnl = (exit_price - entry_price) * direction
                    trades.append({
                        'entry_idx': entry_idx,
                        'exit_idx': i,
                        'direction': direction,
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'pnl': pnl,
                        'exit_reason': exit_reason
                    })
                    in_trade = False

            else:
                # Check for new entry
                if entry_signals[i] != 0:
                    in_trade = True
                    entry_idx = i
                    entry_price = close[i]
                    direction = int(entry_signals[i])
                    atr_val = atr[i] if atr[i] > 0 else close[i] * 0.001

                    if direction == 1:
                        sl = entry_price - (self.sl_mult * atr_val)
                        tp = entry_price + (self.tp_mult * atr_val)
                    else:
                        sl = entry_price + (self.sl_mult * atr_val)
                        tp = entry_price - (self.tp_mult * atr_val)

        return trades

    def _calculate_metrics(self, trades: List[Dict]) -> Dict:
        """Calculate performance metrics from trades"""
        if not trades:
            return {'win_rate': 0, 'profit_factor': 0, 'total_pnl': 0, 'avg_pnl': 0}

        wins = [t for t in trades if t['pnl'] > 0]
        losses = [t for t in trades if t['pnl'] <= 0]

        win_rate = len(wins) / len(trades)

        gross_profit = sum(t['pnl'] for t in wins) if wins else 0
        gross_loss = abs(sum(t['pnl'] for t in losses)) if losses else 0.0001
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else gross_profit

        total_pnl = sum(t['pnl'] for t in trades)
        avg_pnl = total_pnl / len(trades)

        # Exit reason breakdown
        exit_reasons = {}
        for t in trades:
            reason = t['exit_reason']
            exit_reasons[reason] = exit_reasons.get(reason, 0) + 1

        return {
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'total_pnl': total_pnl,
            'avg_pnl': avg_pnl,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'exit_reasons': exit_reasons
        }

    def _detect_crossover(self, data):
        signals = np.zeros_like(data)
        for i in range(1, len(data)):
            if data[i-1] <= 0 and data[i] > 0:
                signals[i] = 1
            elif data[i-1] >= 0 and data[i] < 0:
                signals[i] = -1
        return signals

    def _get_state(self, data, config):
        threshold = config.get('threshold', 0.0)
        sig_type = config.get('signal_type', 'threshold')
        state = np.zeros_like(data)

        if sig_type == 'cross_zero':
            state[data > threshold] = 1
            state[data < -threshold] = -1
        else:  # threshold
            state[data > threshold] = 1
            state[data <= threshold] = -1

        return state

    def _generate_params(self, ranges: Dict, defaults: Dict) -> List[Dict]:
        """Generate parameter combinations"""
        if not ranges:
            return [defaults] if defaults else [{}]

        param_sets = []
        for key, r in ranges.items():
            if isinstance(r, list) and len(r) == 3:
                for v in range(r[0], r[1]+1, r[2]):
                    params = defaults.copy()
                    params[key] = v
                    param_sets.append(params)

        return param_sets if param_sets else [defaults] if defaults else [{}]

    def _save_fallback_result(self, symbol: str, timeframe: str, s4: Dict):
        """Save result with default exit when no valid exit found"""
        self.results.append({
            'symbol': symbol,
            'timeframe': timeframe,
            'trigger': s4['trigger'],
            'confirmation': s4['confirmation'],
            'baseline': s4['baseline'],
            'volume': s4['volume'],
            'exit': {'name': 'TRIX', 'params': {'period': 14}, 'signal_type': 'cross_zero'},
            'metrics': {'win_rate': 0, 'profit_factor': 0, 'note': 'default_exit'},
            'trade_count': 0,
            'timestamp': datetime.now().isoformat()
        })
        logger.warning(f"  No valid exit found, using default TRIX(14)")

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
