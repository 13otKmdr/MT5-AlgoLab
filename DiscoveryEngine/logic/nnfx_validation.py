"""
NNFX Strategy Validator
Implements strict NNFX rules:
- 5 Components: Trigger, Confirm, Baseline, Volume, Exit
- Risk: 1.5 ATR SL, 1.0 ATR TP1, Runner Exit
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional, Union
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class TradeResult:
    entry_index: int
    entry_time: pd.Timestamp # NEW: Required for Interleaved Validation
    entry_price: float
    direction: int # 1 or -1
    sl_price: float
    tp1_price: float
    
    tp1_hit: bool = False
    tp1_index: int = -1
    tp1_pips: float = 0.0
    
    runner_closed: bool = False
    runner_index: int = -1
    runner_price: float = 0.0
    runner_pips: float = 0.0
    
    total_pips: float = 0.0

def _ffill_numpy_1d(arr: np.ndarray) -> np.ndarray:
    """Fast forward fill for 1D numpy array"""
    mask = np.isnan(arr)
    if mask.all():
        return arr
    idx = np.where(~mask, np.arange(mask.shape[0]), 0)
    np.maximum.accumulate(idx, out=idx)
    out = arr[idx]
    return out

class NNFXValidator:
    def __init__(self, min_samples: int = 30):
        self.min_samples = min_samples

    def align_data(self, data: Dict[str, np.ndarray]) -> pd.DataFrame:
        """Align all component buffers into a DataFrame"""
        df = pd.DataFrame(data)
        if 'time' in df.columns:
            df['time'] = pd.to_datetime(df['time']) # Ensure datetime type
            df.set_index('time', inplace=True)
            
        df = df.ffill().dropna() # Fixed deprecation
        return df

    def align_data_numpy(self, data: Dict[str, Union[np.ndarray, pd.Series]]) -> Dict[str, np.ndarray]:
        """Align data using optimized numpy operations (faster than pandas)"""
        # 1. ffill float arrays
        filled_data = {}
        # Assume all arrays same length, checked by caller or implied
        n = len(next(iter(data.values()))) if data else 0

        for k, v in data.items():
            # Ensure numpy array
            v_arr = v.values if hasattr(v, 'values') else v
            if not isinstance(v_arr, np.ndarray):
                v_arr = np.array(v_arr)

            if v_arr.dtype.kind == 'f': # Float
                filled_data[k] = _ffill_numpy_1d(v_arr)
            else:
                filled_data[k] = v_arr

        # 2. dropna (rows with any NaN in float columns)
        valid_mask = np.ones(n, dtype=bool)

        for v in filled_data.values():
            if v.dtype.kind == 'f':
                valid_mask &= ~np.isnan(v)

        # Apply mask
        final_data = {k: v[valid_mask] for k, v in filled_data.items()}
        return final_data

    def apply_alignment_filter(self, c1_signals: np.ndarray, c2_aligned: np.ndarray,
                               vol_aligned: np.ndarray, grace_period: int = 1) -> np.ndarray:
        """
        Alignment Filter: Signal is valid when C1, C2, and Volume are all aligned.
        No requirement for the trigger to have "just flipped" - only current alignment matters.

        Args:
            c1_signals: Primary confirmation signals (1=buy, -1=sell, 0=none)
            c2_aligned: Boolean array - True if C2 agrees with C1 direction
            vol_aligned: Boolean array - True if Volume indicator confirms
            grace_period: Deprecated, kept for API compatibility

        Returns:
            Filtered signals where all components are aligned
        """
        # Vectorized: Signal is valid when C1 has a direction AND C2+Volume agree
        final_signals = np.where(
            (c1_signals != 0) & c2_aligned & vol_aligned,
            c1_signals,
            0
        )

        return final_signals

    def detect_baseline_cross(self, price: np.ndarray, baseline: np.ndarray) -> np.ndarray:
        """
        Detect baseline crossover events.
        
        Returns:
            Array with 1 (bullish cross), -1 (bearish cross), 0 (no cross)
        """
        crosses = np.zeros(len(price), dtype=int)
        
        for i in range(1, len(price)):
            prev_above = price[i-1] > baseline[i-1]
            curr_above = price[i] > baseline[i]
            
            if not prev_above and curr_above:
                crosses[i] = 1  # Bullish cross
            elif prev_above and not curr_above:
                crosses[i] = -1  # Bearish cross
        
        return crosses

    def apply_bridge_too_far(self, signals: np.ndarray, c1_buffer: np.ndarray,
                             baseline_cross: np.ndarray, threshold: int = 7) -> np.ndarray:
        """
        Bridge Too Far Rule: Skip trade if C1 signaled 7+ candles before 
        baseline cross and held that signal continuously.
        
        Only applies to baseline entry setups (where baseline cross triggers consideration).
        
        Args:
            signals: Entry signals to filter
            c1_buffer: Raw C1 indicator values (for direction check)
            baseline_cross: Baseline cross events (1=bullish, -1=bearish, 0=none)
            threshold: Number of candles for "stale" signal (default: 7)
        
        Returns:
            Filtered signals with stale entries removed
        """
        filtered = signals.copy()
        
        for i in range(threshold, len(signals)):
            if baseline_cross[i] != 0 and signals[i] != 0:
                direction = baseline_cross[i]
                
                # Check if C1 was continuously signaling same direction for threshold candles
                c1_continuous = True
                for j in range(i - threshold, i):
                    # C1 must have been agreeing with the direction throughout
                    if direction == 1 and c1_buffer[j] <= 0:
                        c1_continuous = False
                        break
                    elif direction == -1 and c1_buffer[j] >= 0:
                        c1_continuous = False
                        break
                
                if c1_continuous:
                    # Signal is stale - C1 has been signaling too long before baseline agreed
                    filtered[i] = 0
                    logger.debug(f"Bridge Too Far: Skipped signal at index {i} (C1 held {threshold}+ candles)")
        
        return filtered

    def generate_signals(self, df_or_dict: Union[pd.DataFrame, Dict[str, np.ndarray]], config: Dict) -> np.ndarray:
        """Vectorized signal generation based on 5 components with 1-ATR Distance Rule"""
        # Helper to get values
        def get_val(key):
            if isinstance(df_or_dict, pd.DataFrame):
                return df_or_dict[key].values
            val = df_or_dict[key]
            if hasattr(val, 'values'):
                return val.values
            return val

        # 1. Trigger (Crossover or Threshold)
        # Assumes normalized libraries returning comparable signals
        # For simplicity in this factory, we assume buffers are already signal-like or we have logic
        # Implementation depends on the specific indicator types
        
        # Placeholder: Assume Inputs are 'trigger', 'confirm', 'baseline', 'volume', 'close', 'atr'
        trigger = get_val('trigger')
        confirm = get_val('confirm')
        base = get_val('baseline')
        vol = get_val('volume')
        price = get_val('close')
        atr = get_val('atr')
        
        # Logic:
        # Buy: Trigger > 0, Confirm > 0, Price > Baseline, Vol > MinVol
        # Sell: Trigger < 0, Confirm < 0, Price < Baseline, Vol > MinVol
        # 1-ATR Distance Rule: Abs(Price - Baseline) <= 1.0 * ATR
        
        distance = np.abs(price - base)
        atr_filter = distance <= (1.0 * atr)
        
        buy_sig = (trigger > 0) & (confirm > 0) & (price > base) & (vol > 0) & atr_filter
        sell_sig = (trigger < 0) & (confirm < 0) & (price < base) & (vol > 0) & atr_filter
        
        base_signals = np.zeros(len(price), dtype=int)
        base_signals[buy_sig] = 1
        base_signals[sell_sig] = -1
        
        # Filter: Only take NEW signals (crossover) ?
        # NNFX usually enters on Confirmation agreement.
        # Let's simple filter for "change of state"
        # signals = np.zeros_like(base_signals)
        # signals[1:] = np.where(base_signals[1:] != base_signals[:-1], base_signals[1:], 0)
        
        return base_signals

    def simulate_trades(self, 
                        df_or_dict: Union[pd.DataFrame, Dict[str, np.ndarray]],
                        signals: np.ndarray, 
                        atr_multiplier_sl: float = 1.5,
                        atr_multiplier_tp1: float = 1.0) -> List[TradeResult]:
        """Iterative trade simulation with split exits"""
        
        trades = []
        in_trade = False
        current_trade = None
        
        if isinstance(df_or_dict, pd.DataFrame):
            df = df_or_dict
            high = df['high'].values
            low = df['low'].values
            close = df['close'].values
            atr = df['atr'].values
            exit_ind = df['exit'].values # Optional exit indicator
            get_time = lambda idx: df.index[idx]
        else:
            data = df_or_dict
            def _get_arr(key):
                val = data[key]
                if hasattr(val, 'values'): return val.values
                return val

            high = _get_arr('high')
            low = _get_arr('low')
            close = _get_arr('close')
            atr = _get_arr('atr')
            exit_ind = _get_arr('exit')
            time_arr = _get_arr('time')
            get_time = lambda idx: pd.Timestamp(time_arr[idx])

        n = len(close)
        
        for i in range(1, n):
            # Check Open Trade
            if in_trade:
                t = current_trade
                
                # Hit SL?
                sl_hit = False
                if t.direction == 1:
                    if low[i] <= t.sl_price: sl_hit = True
                else:
                    if high[i] >= t.sl_price: sl_hit = True
                
                if sl_hit:
                    # Close All
                    loss_price = t.sl_price # Slippage ignored
                    loss_pips = (loss_price - t.entry_price) * t.direction
                    # If TP1 wasn't hit, full loss
                    if not t.tp1_hit:
                        t.total_pips = loss_pips * 1.0 # Full position
                    else:
                        # TP1 was hit, Runner hit B/E setup or SL
                        # Usually move SL to entry after TP1
                        t.runner_pips = (t.entry_price - t.entry_price) # Breakeven
                        t.total_pips = t.tp1_pips * 0.5 + t.runner_pips * 0.5
                    
                    t.runner_closed = True
                    t.runner_index = i
                    trades.append(t)
                    in_trade = False
                    continue

                # Hit TP1?
                if not t.tp1_hit:
                    tp1_hit = False
                    if t.direction == 1 and high[i] >= t.tp1_price: tp1_hit = True
                    if t.direction == -1 and low[i] <= t.tp1_price: tp1_hit = True
                    
                    if tp1_hit:
                        t.tp1_hit = True
                        t.tp1_index = i
                        t.tp1_pips = (t.tp1_price - t.entry_price) * t.direction
                        # Move SL to Breakeven
                        t.sl_price = t.entry_price 

                # Runner Exit Logic (Trend Cross or Exit Indicator)
                # Exit if Price crosses Baseline opposite way OR Exit Ind flips
                # Simplified: Exit Indicator Flips against trade
                if t.tp1_hit: # Only manage runner if TP1 hit? Or always? NNFX: Always manage.
                    exit_signal = False
                    # Example Exit: Exit Indicator (e.g., TRIX) flips opposite
                    if t.direction == 1 and exit_ind[i] < 0: exit_signal = True
                    if t.direction == -1 and exit_ind[i] > 0: exit_signal = True
                    
                    if exit_signal:
                        t.runner_closed = True
                        t.runner_index = i
                        t.runner_price = close[i]
                        t.runner_pips = (close[i] - t.entry_price) * t.direction
                        t.total_pips = t.tp1_pips * 0.5 + t.runner_pips * 0.5
                        trades.append(t)
                        in_trade = False
                        continue

            # Check New Entry
            if not in_trade and signals[i] != 0:
                direction = signals[i]
                entry_price = close[i]
                cur_atr = atr[i]
                # Handle Time Index (Assumes df index is DatetimeIndex or 'time' column exists)
                # If df was aligned by validator, index is usually the time.
                entry_time = get_time(i)
                
                sl_dist = cur_atr * atr_multiplier_sl
                tp1_dist = cur_atr * atr_multiplier_tp1
                
                sl = entry_price - (sl_dist * direction)
                tp1 = entry_price + (tp1_dist * direction)
                
                current_trade = TradeResult(
                    entry_index=i,
                    entry_time=entry_time,
                    entry_price=entry_price,
                    direction=direction,
                    sl_price=sl,
                    tp1_price=tp1
                )
                in_trade = True
                
        return trades

    def calculate_metrics(self, trades: List[TradeResult]) -> Dict:
        """Calculate aggregate metrics from trade list (Standard)"""
        if not trades:
            return {"win_rate": 0, "total_pips": 0, "total_trades": 0, "total_profit": 0, "score": 0}
            
        total_pips = sum(t.total_pips for t in trades)
        wins = sum(1 for t in trades if t.total_pips > 0)
        losses = sum(1 for t in trades if t.total_pips <= 0)
        win_rate = wins / len(trades)
        
        return {
            "total_trades": len(trades),
            "win_rate": win_rate,
            "total_pips": total_pips,
            "wins": wins,
            "losses": losses,
            "avg_pips": total_pips / len(trades),
            "total_profit": total_pips # Using pips as proxy for profit in discovery
        }

    def calculate_interleaved_metrics(self, trades: List[TradeResult], timeframe: str = "D1") -> Dict:
        """
        Calculate metrics using Walk-Forward Interleaved validation
        Odd Months = In-Sample (Training)
        Even Months = Out-of-Sample (Validation)
        
        Dynamic validation thresholds based on timeframe:
        - D1: Win Rate > 50%
        - H1/H4: Win Rate > 35% if Profit Factor > 1.3
        """
        if not trades:
            return {
                "is_metrics": {"win_rate": 0, "total_trades": 0}, 
                "oos_metrics": {"win_rate": 0, "total_trades": 0},
                "robustness_score": 0,
                "passed": False
            }

        is_trades = []
        oos_trades = []

        for t in trades:
            # Check month (1-12)
            month = t.entry_time.month
            if month % 2 != 0: # Odd (1, 3, 5...)
                is_trades.append(t)
            else: # Even (2, 4, 6...)
                oos_trades.append(t)
        
        is_m = self.calculate_metrics(is_trades)
        oos_m = self.calculate_metrics(oos_trades)
        
        # Calculate Profit Factor
        def calc_profit_factor(trades_list):
            if not trades_list: return 0
            gross_profit = sum(t.total_pips for t in trades_list if t.total_pips > 0)
            gross_loss = abs(sum(t.total_pips for t in trades_list if t.total_pips <= 0))
            return gross_profit / gross_loss if gross_loss > 0 else 0
        
        is_pf = calc_profit_factor(is_trades)
        oos_pf = calc_profit_factor(oos_trades)
        
        # Robustness Logic with Dynamic Thresholds
        is_wr = is_m['win_rate']
        oos_wr = oos_m['win_rate']
        
        # Avoid division by zero
        if is_wr > 0:
            variation = (is_wr - oos_wr) / is_wr
        else:
            variation = 1.0 # Max penalty
            
        robustness_score = 1.0 - abs(variation) # 1.0 is perfect match
        
        # Dynamic validation based on timeframe
        passed = False
        if timeframe == "D1":
            # Daily: Keep strict Win Rate > 50%
            if is_wr > 0.50 and oos_wr > 0.45 and abs(variation) < 0.20:
                passed = True
        else:
            # Intraday (H1/H4): Lower Win Rate threshold if Profit Factor is strong
            if oos_pf > 1.3:
                # Allow lower win rate with strong profit factor
                if is_wr > 0.35 and oos_wr > 0.30 and abs(variation) < 0.25:
                    passed = True
            else:
                # Standard thresholds if PF not strong enough
                if is_wr > 0.50 and oos_wr > 0.45 and abs(variation) < 0.20:
                    passed = True
            
        return {
            "is_metrics": is_m,
            "oos_metrics": oos_m,
            "is_profit_factor": is_pf,
            "oos_profit_factor": oos_pf,
            "robustness_score": robustness_score,
            "variation_pct": variation,
            "passed": passed
        }
