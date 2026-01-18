"""
Dynamic NNFX Strategy
Can load any trigger+confirmation combination from configuration
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from typing import Dict, Any

# Add execution path for IndicatorLibrary
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "execution"))
from indicators_library import IndicatorLibrary

class DynamicNNFXStrategy:
    """
    Dynamic Strategy that loads indicators from config
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize strategy with configuration
        
        Args:
            config: Strategy config dict containing:
                   - trigger: {name, params}
                   - confirmation: {name, params}
                   - timeframe
        """
        self.config = config
        self.trigger_cfg = config.get("trigger", {})
        self.confirm_cfg = config.get("confirmation", {})
        
        # Indicator buffers
        self.trigger_data = None
        self.confirm_data = None
        self.atr = None
        self.ema_baseline = None
        
        # Price data
        self.high = None
        self.low = None
        self.close = None
        
        # Risk params
        self.atr_period = 14
        self.atr_mult = 1.5 # Default
        self.ema_period = 200 # Default baseline
        
        # Extract params for baseline/ATR if provided in extra config ?
        # For now using defaults or extracting from params if possible
        
    def calculate_indicators(self, price_data: pd.DataFrame):
        """Calculate all indicators"""
        self.high = price_data['high'].values
        self.low = price_data['low'].values
        self.close = price_data['close'].values
        
        lib = IndicatorLibrary
        
        # 1. Trigger
        t_name = self.trigger_cfg["name"].upper()
        t_params = self._parse_params(self.trigger_cfg["params"])
        self.trigger_data = self._calc_indicator(lib, t_name, t_params)
        
        # 2. Confirmation
        c_name = self.confirm_cfg["name"].upper()
        c_params = self._parse_params(self.confirm_cfg["params"])
        self.confirm_data = self._calc_indicator(lib, c_name, c_params)
        
        # 3. ATR & Baseline (Std NNFX components)
        self.atr = lib.atr(self.high, self.low, self.close, self.atr_period)
        self.ema_baseline = lib.ema(self.close, self.ema_period)
        
    def _parse_params(self, params_str_or_list) -> dict:
        """Convert param list/string to dict for library calls"""
        # This mapping needs to cover all indicators used in Discovery
        # params come as list from JSON: [14] or [12, 26, 9]
        if isinstance(params_str_or_list, str):
            import ast
            try:
                p_list = ast.literal_eval(params_str_or_list)
            except:
                p_list = []
        else:
            p_list = params_str_or_list
            
        return p_list

    def _calc_indicator(self, lib, name, p_list):
        """Helper to call library functions"""
        if name in ["RSI", "CCI", "TRIX", "MOMENTUM", "ROC", "AROON", "QQE"]:
            period = p_list[0] if p_list else 14
            if name == "RSI": return lib.rsi(self.close, period)
            if name == "CCI": return lib.cci(self.high, self.low, self.close, period)
            if name == "TRIX": return lib.trix(self.close, period)
            if name == "MOMENTUM": return lib.momentum(self.close, period)
            if name == "ROC": return lib.roc(self.close, period)
            if name == "AROON": return lib.aroon(self.high, self.low, period)
            if name == "QQE": return lib.qqe(self.close, period)
            
        elif name in ["IMPULSE_MACD", "MACD"]:
            fast = p_list[0] if len(p_list) > 0 else 12
            slow = p_list[1] if len(p_list) > 1 else 26
            sig = p_list[2] if len(p_list) > 2 else 9
            if name == "IMPULSE_MACD": return lib.impulse_macd(self.close, fast, slow, sig)
            return lib.macd(self.close, fast, slow, sig) # Not in lib yet? Check.
            
        elif name == "STOCHASTIC":
            k = p_list[0] if len(p_list) > 0 else 5
            return lib.stochastic(self.high, self.low, self.close, k)
            
        return np.zeros_like(self.close)

    def get_signal(self, index: int) -> int:
        """
        Get signal at specific index
        Returns: 1 (Buy), -1 (Sell), 0 (Neutral)
        """
        if index < self.ema_period: return 0
        
        # 1. Trigger Signal
        trig = 0
        t_name = self.trigger_cfg["name"].upper()
        t_val = self.trigger_data[index]
        t_prev = self.trigger_data[index-1]
        
        # Cross Zero logic (TRIX, MACD, ROC, CCI)
        if t_name in ["TRIX", "IMPULSE_MACD", "ROC", "CCI"]:
            if t_prev <= 0 and t_val > 0: trig = 1
            elif t_prev >= 0 and t_val < 0: trig = -1
            
        # Cross Level logic (RSI, MOMENTUM)
        elif t_name == "RSI":
            level = 50
            if t_prev <= level and t_val > level: trig = 1
            elif t_prev >= level and t_val < level: trig = -1
        elif t_name == "MOMENTUM":
            level = 100
            if t_prev <= level and t_val > level: trig = 1
            elif t_prev >= level and t_val < level: trig = -1
            
        if trig == 0: return 0
        
        # 2. Confirmation
        conf = False
        c_name = self.confirm_cfg["name"].upper()
        c_val = self.confirm_data[index]
        
        # Threshold logic
        if c_name == "AROON":
            threshold = 0 # Oscillator -100 to 100
            if trig == 1 and c_val > threshold: conf = True
            if trig == -1 and c_val < -threshold: conf = True # Aroon Osc is usually directional
            
        elif c_name in ["CCI", "ROC", "TRIX", "IMPULSE_MACD"]:
            if trig == 1 and c_val > 0: conf = True
            if trig == -1 and c_val < 0: conf = True
            
        elif c_name in ["RSI", "STOCHASTIC", "QQE"]:
            threshold = 50
            if trig == 1 and c_val > threshold: conf = True
            if trig == -1 and c_val < threshold: conf = True
        
        elif c_name == "MOMENTUM":
            threshold = 100
            if trig == 1 and c_val > threshold: conf = True
            if trig == -1 and c_val < threshold: conf = True
            
        if not conf: return 0
        
        # 3. Baseline Filter
        # Buy: Close > EMA
        # Sell: Close < EMA
        # if trig == 1 and self.close[index] <= self.ema_baseline[index]: return 0
        # if trig == -1 and self.close[index] >= self.ema_baseline[index]: return 0
        
        return trig
