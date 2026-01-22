"""
Dynamic NNFX Strategy
Can load any trigger+confirmation combination from configuration
Expanded to 5-slot NNFX architecture with timing rules.
"""
import sys
import logging
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, Optional

# Add execution path for IndicatorLibrary
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "execution"))
from indicators_library import IndicatorLibrary

logger = logging.getLogger(__name__)

class DynamicNNFXStrategy:
    """
    Dynamic Strategy that loads indicators from config (Baseline, C1, C2, Vol, Exit)
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize strategy with configuration
        """
        self.config = config
        self.baseline_cfg = config.get("baseline", {"name": "EMA", "params": [200]})
        self.c1_cfg = config.get("trigger", config.get("c1", {})) # 'trigger' is C1 in Discovery
        self.c2_cfg = config.get("confirmation", config.get("c2", {})) # 'confirmation' is C2
        self.vol_cfg = config.get("volume", {"name": "VolumeOscillator", "params": [5, 10]})
        self.exit_cfg = config.get("exit", {"name": "TRIX", "params": [14]})
        
        # Indicator buffers
        self.baseline_data = None
        self.c1_data = None
        self.c2_data = None
        self.vol_data = None
        self.exit_data = None
        self.atr = None
        
        # Price data
        self.high = None
        self.low = None
        self.close = None
        
        # Risk params
        self.atr_period = config.get("atr_period", 14)
        self.atr_mult = config.get("atr_multiplier", 1.5)
        self.max_hold_candles = config.get("max_hold", 50)
        
    def calculate_indicators(self, price_data: pd.DataFrame):
        """Calculate all indicators"""
        self.high = price_data['high'].values
        self.low = price_data['low'].values
        self.close = price_data['close'].values
        
        lib = IndicatorLibrary
        
        # 1. Baseline
        self.baseline_data = self._calc_indicator(lib, self.baseline_cfg["name"].upper(), self._parse_params(self.baseline_cfg["params"]))
        
        # 2. C1 (Trigger)
        self.c1_data = self._calc_indicator(lib, self.c1_cfg["name"].upper(), self._parse_params(self.c1_cfg["params"]))
        
        # 3. C2 (Confirmation)
        self.c2_data = self._calc_indicator(lib, self.c2_cfg["name"].upper(), self._parse_params(self.c2_cfg["params"]))
        
        # 4. Volume
        self.vol_data = self._calc_indicator(lib, self.vol_cfg["name"].upper(), self._parse_params(self.vol_cfg["params"]))
        
        # 5. Exit
        self.exit_data = self._calc_indicator(lib, self.exit_cfg["name"].upper(), self._parse_params(self.exit_cfg["params"]))
        
        # ATR for risk
        self.atr = lib.atr(self.high, self.low, self.close, self.atr_period)
        
    def _parse_params(self, params) -> list:
        """Helper to ensure params are list"""
        if isinstance(params, list): return params
        if isinstance(params, (int, float)): return [params]
        return []

    def _calc_indicator(self, lib, name, p_list):
        """Helper to call library functions"""
        if name in ["RSI", "CCI", "TRIX", "MOMENTUM", "ROC", "AROON", "QQE", "EMA", "SMA"]:
            period = p_list[0] if p_list else 14
            if name == "RSI": return lib.rsi(self.close, period)
            if name == "CCI": return lib.cci(self.high, self.low, self.close, period)
            if name == "TRIX": return lib.trix(self.close, period)
            if name == "MOMENTUM": return lib.momentum(self.close, period)
            if name == "ROC": return lib.roc(self.close, period)
            if name == "AROON": return lib.aroon(self.high, self.low, period)
            if name == "QQE": return lib.qqe(self.close, period)
            if name == "EMA": return pd.Series(self.close).ewm(span=period, adjust=False).mean().values
            if name == "SMA": return pd.Series(self.close).rolling(window=period).mean().values
            
        elif name in ["IMPULSE_MACD", "MACD", "VOLUMEOXCILLATOR", "VOLUMEOX"]:
            fast = p_list[0] if len(p_list) > 0 else 12
            slow = p_list[1] if len(p_list) > 1 else 26
            sig = p_list[2] if len(p_list) > 2 else 9
            if name == "IMPULSE_MACD": return lib.impulse_macd(self.close, fast, slow, sig)
            if "VOLUME" in name:
                # Mock VolumeOscillator logic: (ShortEMA - LongEMA) / LongEMA
                s = pd.Series(self.close).ewm(span=fast, adjust=False).mean()
                l = pd.Series(self.close).ewm(span=slow, adjust=False).mean()
                return ((s - l) / l).values
            return lib.macd(self.close, fast, slow, sig)
            
        return np.zeros_like(self.close)

    def get_entry_signal(self, index: int) -> bool:
        """
        Check for entry signal at index (NNFX logic)
        Supports One-Candle Rule and Bridge Too Far.
        """
        if index < 200: return False # Warmup
        
        # 1. Detect C1 trigger (Current or Previous for One-Candle)
        trig_now = self._get_trig_dir(index)
        trig_prev = self._get_trig_dir(index - 1)
        
        # One-Candle Rule state
        c1_direction = 0
        is_delayed = False
        
        if trig_now != 0:
            c1_direction = trig_now
        elif trig_prev != 0:
            c1_direction = trig_prev
            is_delayed = True
            
        if c1_direction == 0: return False
        
        # 2. Check Confirmation 2 and Volume (MUST align now)
        c2_val = self.c2_data[index]
        vol_val = self.vol_data[index]
        
        c2_ok = (c1_direction == 1 and c2_val > 0) or (c1_direction == -1 and c2_val < 0)
        vol_ok = vol_val > 0
        
        if not (c2_ok and vol_ok): return False
        
        # 3. Baseline Filter
        # Must be on right side of baseline
        price = self.close[index]
        base = self.baseline_data[index]
        if c1_direction == 1 and price <= base: return False
        if c1_direction == -1 and price >= base: return False
        
        # 4. Bridge Too Far Rule
        # If C1 signaled 7+ candles before baseline cross (when baseline is the entry anchor)
        # Here we check if price JUST crossed baseline or if baseline was already agreed
        prev_price = self.close[index-1]
        prev_base = self.baseline_data[index-1]
        is_base_cross = (prev_price <= prev_base and price > base) if c1_direction == 1 else (prev_price >= prev_base and price < base)
        
        if is_base_cross:
            # Check how long C1 has been signaling
            stale_threshold = 7
            c1_age = 0
            for i in range(1, stale_threshold + 1):
                if self._get_trig_dir(index - i) == c1_direction:
                    c1_age += 1
                else:
                    break
            
            if c1_age >= stale_threshold:
                # logger.debug(f"Bridge Too Far at index {index}")
                return False
                
        return True

    def _get_trig_dir(self, index: int) -> int:
        """Detect C1 (Trigger) direction at index"""
        val = self.c1_data[index]
        prev = self.c1_data[index-1]
        name = self.c1_cfg["name"].upper()
        
        if name in ["TRIX", "IMPULSE_MACD", "ROC", "CCI"]:
            if prev <= 0 and val > 0: return 1
            if prev >= 0 and val < 0: return -1
        elif name == "RSI":
            if prev <= 50 and val > 50: return 1
            if prev >= 50 and val < 50: return -1
        return 0

    def get_exit_levels(self, entry_price: float, index: int) -> Tuple[float, float]:
        """Calculate ATR-based levels"""
        atr = self.atr[index]
        # Detect direction from signal logic? Or pass it?
        # In engine.py, it calls this after get_entry_signal is True.
        # We need direction. Let's re-run detection for current index.
        direction = self._get_trig_dir(index)
        if direction == 0: direction = self._get_trig_dir(index - 1) # One candle check
        
        sl = entry_price - (direction * self.atr_mult * atr)
        tp = entry_price + (direction * 1.0 * atr) # TP1 is 1xATR
        return sl, tp

    def check_exit(self, entry_index: int, current_index: int, 
                   entry_price: float, stop_loss: float, take_profit: float) -> Tuple[bool, Optional[float], Optional[str]]:
        """Check for exit indicator flip or hard levels"""
        # Determine direction
        direction = 1 if (take_profit and take_profit > entry_price) or (stop_loss and stop_loss < entry_price) else -1
        
        # 1. Max Hold
        if current_index - entry_index >= self.max_hold_candles:
            return True, self.close[current_index], "max_hold"
            
        # 2. Hard Stop Loss
        if direction == 1 and self.low[current_index] <= stop_loss:
            return True, stop_loss, "stop_loss"
        if direction == -1 and self.high[current_index] >= stop_loss:
            return True, stop_loss, "stop_loss"
            
        # 3. Take Profit (managed by Engine for partials usually, but here for completeness)
        if take_profit:
            if direction == 1 and self.high[current_index] >= take_profit:
                return True, take_profit, "take_profit"
            if direction == -1 and self.low[current_index] <= take_profit:
                return True, take_profit, "take_profit"
                
        # 4. Exit Indicator (Flipped opposite)
        exit_val = self.exit_data[current_index]
        if direction == 1 and exit_val < 0:
            return True, self.close[current_index], "exit_indicator"
        if direction == -1 and exit_val > 0:
            return True, self.close[current_index], "exit_indicator"
            
        return False, None, None

    def get_strategy_info(self) -> dict:
        return {
            "name": f"DynamicNNFX_{self.c1_cfg.get('name')}",
            "c1": self.c1_cfg.get("name"),
            "c2": self.c2_cfg.get("name"),
            "baseline": self.baseline_cfg.get("name"),
            "volume": self.vol_cfg.get("name"),
            "exit": self.exit_cfg.get("name")
        }
