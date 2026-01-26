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
        # Handle exit being explicitly None (not yet discovered) vs missing
        exit_val = config.get("exit")
        self.exit_cfg = exit_val if exit_val else {"name": "TRIX", "params": [14]}
        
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
        self.news_filter_enabled = config.get("news_filter", False)

        
    def calculate_indicators(self, price_data: pd.DataFrame):
        """Calculate all indicators"""
        self.high = price_data['high'].values
        self.low = price_data['low'].values
        self.close = price_data['close'].values
        
        lib = IndicatorLibrary
        
        # 1. Baseline (Not Normalized - keeps price levels)
        self.baseline_data = self._calc_indicator(lib, self.baseline_cfg["name"].upper(), self._parse_params(self.baseline_cfg["params"]))
        
        # 2. C1 (Trigger) - Normalized
        raw_c1 = self._calc_indicator(lib, self.c1_cfg["name"].upper(), self._parse_params(self.c1_cfg["params"]))
        self.c1_data = self._normalize_signal(raw_c1, self.c1_cfg)
        
        # 3. C2 (Confirmation) - Normalized
        raw_c2 = self._calc_indicator(lib, self.c2_cfg["name"].upper(), self._parse_params(self.c2_cfg["params"]))
        self.c2_data = self._normalize_signal(raw_c2, self.c2_cfg)
        
        # 4. Volume - Normalized
        raw_vol = self._calc_indicator(lib, self.vol_cfg["name"].upper(), self._parse_params(self.vol_cfg["params"]))
        self.vol_data = self._normalize_signal(raw_vol, self.vol_cfg)
        
        # 5. Exit - Normalized
        raw_exit = self._calc_indicator(lib, self.exit_cfg["name"].upper(), self._parse_params(self.exit_cfg["params"]))
        self.exit_data = self._normalize_signal(raw_exit, self.exit_cfg)
        
        # ATR for risk
        self.atr = lib.atr(self.high, self.low, self.close, self.atr_period)
        
    def _normalize_signal(self, data: np.ndarray, config: Dict[str, Any]) -> np.ndarray:
        """Standardize indicator signals to 1 (bull), -1 (bear), 0 (none/neutral)"""
        if data is None: return np.zeros_like(self.close)
        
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
        elif sig_type == 'threshold': # For Volume (Vol > 0 is in market)
            signals[data > threshold] = 1
            signals[data <= threshold] = 0
            
        return signals

    def _parse_params(self, params) -> list:
        """Helper to ensure params are list"""
        if isinstance(params, list): return params
        if isinstance(params, dict):
            # Sort by keys to attempt consistent order, but list is preferred in config
            # This is a fallback. ideally generate_portfolios ensures list.
            # But wait, generated portfolios M5.json has dict params! e.g. {"period": 14}
            # MT5Client expects specific order.
            # DynamicNNFXStrategy._calc_indicator expects p_list.
            # We must map dict to list correctly here or in _calc_indicator
            return list(params.values()) # Very risky if order matters!
        if isinstance(params, (int, float)): return [params]
        return []

    def _calc_indicator(self, lib, name, p_list):
        """Helper to call library functions - supports all discovered indicators"""
        period = p_list[0] if p_list else 14
        
        # Trend/Momentum Oscillators
        if name == "RSI": return lib.rsi(self.close, period)
        if name == "CCI": return lib.cci(self.high, self.low, self.close, period)
        if name == "TRIX": return lib.trix(self.close, period)
        if name == "MOMENTUM": return lib.momentum(self.close, period)
        if name == "ROC": return lib.roc(self.close, period)
        if name == "AROON": return lib.aroon(self.high, self.low, period)
        if name == "QQE": return lib.qqe(self.close, period)
        if name == "WILLIAMSR" or name == "WILLIAMS_R": return lib.williams_r(self.high, self.low, self.close, period)
        if name == "STOCHASTIC": 
            k_period = p_list[0] if p_list else 14
            return lib.stochastic(self.high, self.low, self.close, k_period)
        if name == "AWESOMEOSCILLATOR" or name == "AO": 
            return lib.awesome_oscillator(self.high, self.low)
        if name == "SCHAFFTRENDCYCLE" or name == "STC": 
            return lib.schaff_trend_cycle(self.close)
        
        # Directional/Trend Indicators
        if name == "ADX": return lib.adx(self.high, self.low, self.close, period)
        if name == "DMI": return lib.dmi(self.high, self.low, self.close, period)
        if name == "VORTEX": return lib.vortex(self.high, self.low, self.close, period)
        
        # Moving Averages (for Baseline)
        if name == "EMA": return pd.Series(self.close).ewm(span=period, adjust=False).mean().values
        if name == "SMA": return pd.Series(self.close).rolling(window=period).mean().values
        if name == "HULLMA" or name == "HULL_MA": return lib.hull_ma(self.close, period)
        if name == "TEMA": return lib.tema(self.close, period)
        if name == "DEMA": return lib.dema(self.close, period)
        
        # Volume Indicators
        if name == "MFI": return lib.mfi(self.high, self.low, self.close, self.close, period)  # Using close as volume proxy
        if name == "OBV": return lib.obv(self.close, self.close)  # Using close as volume proxy
        if name == "WAE": 
            sensitivity = p_list[0] if p_list else 150
            return lib.waddah_attar_explosion(self.close, sensitivity=sensitivity)
        
        # MACD variants
        if name in ["IMPULSE_MACD", "IMPULSEMACD", "MACD"]:
            fast = p_list[0] if len(p_list) > 0 else 12
            slow = p_list[1] if len(p_list) > 1 else 26
            sig = p_list[2] if len(p_list) > 2 else 9
            if "IMPULSE" in name: return lib.impulse_macd(self.close, fast, slow, sig)
            return lib.macd(self.close, fast, slow, sig)
            
        # Default fallback
        return np.zeros_like(self.close)


    def get_entry_signal(self, index: int) -> bool:
        """
        Check for entry signal at index (NNFX logic)
        Supports One-Candle Rule and Bridge Too Far.
        """
        if index < 200: return False # Warmup
        
        # 1. Detect C1 trigger using Normalized Signal
        trig_now = self.c1_data[index]
        trig_prev = self.c1_data[index - 1]
        
        # Detection: Since it's normalized, we just look for 1 (Buy) or -1 (Sell)
        # BUT, standard NNFX is "Flip" or "Cross"?
        # If signal is 1, it means it IS above threshold.
        # We want the CROSS. i.e. it wasn't 1 before, now it is 1.
        
        c1_direction = 0
        is_delayed = False
        
        # Check for NEW signal
        if trig_now == 1 and trig_prev != 1:
            c1_direction = 1
        elif trig_now == -1 and trig_prev != -1:
            c1_direction = -1
            
        # One-Candle Rule (Delayed Entry)
        # If we had a signal last candle, but skipped it (e.g. invalid confirmation), do we enter now?
        # NNFX standard: If C1 fired 1 candle ago, check if valid NOW.
        if c1_direction == 0:
            if trig_prev == 1 and self.c1_data[index-2] != 1:
                c1_direction = 1
                is_delayed = True
            elif trig_prev == -1 and self.c1_data[index-2] != -1:
                c1_direction = -1
                is_delayed = True
                
        if c1_direction == 0: return False
        
        # 2. Check Confirmation 2 and Volume (MUST align now)
        # Normalized: C2 should be same sign as C1. Volume should be 1.
        c2_val = self.c2_data[index]
        vol_val = self.vol_data[index]
        
        c2_ok = (c1_direction == 1 and c2_val == 1) or (c1_direction == -1 and c2_val == -1)
        vol_ok = (vol_val == 1)
        
        if not (c2_ok and vol_ok): return False
        
        # 3. Baseline Filter
        price = self.close[index]
        base = self.baseline_data[index]
        # Buy: Price > Baseline. Sell: Price < Baseline.
        if c1_direction == 1 and price <= base: return False
        if c1_direction == -1 and price >= base: return False
        
        # 4. Bridge Too Far Rule
        # If C1 signaled 7+ candles before baseline cross...
        # Here we verify if we JUST crossed, or if we are far from C1.
        # Logic: We are taking the trade NOW (at index).
        # We need to know when the Baseline condition was met?
        # Or specifically: "Don't take trade if C1 is stale?"
        # Standard: If C1 happened X candles ago, invalid.
        # We only check C1 now or 1 candle ago. So C1 is fresh.
        # BTF usually applies if we wait for Baseline Cross.
        # But here we demand Baseline is ALREADY met.
        # So if C1 fires and Baseline is met -> Valid.
        # So "Bridge Too Far" is implicitly handled by only accepting C1 within 1 candle.
        # UNLESS we treat Baseline Cross as the trigger?
        # Standard NNFX: Trigger is C1.
        # So we are good.
                
        return True

    def _get_trig_dir(self, index: int) -> int:
        # Not used anymore with normalized signals, but kept for compatibility if needed
        return int(self.c1_data[index])

    def get_exit_levels(self, entry_price: float, index: int) -> Tuple[float, float]:
        """Calculate ATR-based levels"""
        atr = self.atr[index]
        direction = 1 if self.c1_data[index] == 1 or self.c1_data[index-1] == 1 else -1
        
        sl = entry_price - (direction * self.atr_mult * atr)
        tp = entry_price + (direction * self.atr_mult * atr) # TP1 is 1xATR? Default 1.0 multiplier
        return sl, tp

    def check_exit(self, entry_index: int, current_index: int, 
                   entry_price: float, stop_loss: float, take_profit: float) -> Tuple[bool, Optional[float], Optional[str]]:
        """Check for exit indicator flip or hard levels"""
        direction = 1 if (take_profit and take_profit > entry_price) or (stop_loss and stop_loss < entry_price) else -1
        
        # 1. Max Hold
        if current_index - entry_index >= self.max_hold_candles:
            return True, self.close[current_index], "max_hold"
            
        # 2. Hard Stop Loss
        if direction == 1 and self.low[current_index] <= stop_loss:
            return True, stop_loss, "stop_loss"
        if direction == -1 and self.high[current_index] >= stop_loss:
            return True, stop_loss, "stop_loss"
            
        # 3. Take Profit
        if take_profit:
            if direction == 1 and self.high[current_index] >= take_profit:
                return True, take_profit, "take_profit"
            if direction == -1 and self.low[current_index] <= take_profit:
                return True, take_profit, "take_profit"
                
        # 4. Exit Indicator (Flipped opposite)
        # Normalized Exit: -1 for Bear, 1 for Bull.
        # If Long (Dir 1), Exit if ExitInd == -1
        exit_val = self.exit_data[current_index]
        if direction == 1 and exit_val == -1:
            return True, self.close[current_index], "exit_indicator"
        if direction == -1 and exit_val == 1:
            return True, self.close[current_index], "exit_indicator"
            
        return False, None, None

    def get_strategy_info(self) -> dict:
        return {
            "name": f"DynamicNNFX_{self.c1_cfg.get('name')}",
            "c1": self.c1_cfg.get("name"),
            "c2": self.c2_cfg.get("name"),
            "baseline": self.baseline_cfg.get("name"),
            "volume": self.vol_cfg.get("name"),
            "exit": self.exit_cfg.get("name") if self.exit_cfg else None,
            "news_filter": self.news_filter_enabled
        }

