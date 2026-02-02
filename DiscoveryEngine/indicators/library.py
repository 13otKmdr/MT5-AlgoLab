from .base import BaseIndicator

import numpy as np
import pandas as pd

class IndicatorLibrary:
    # ========== Volatility Indicators ==========
    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Average True Range"""
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values

    # ========== Baseline/Trend Indicators ==========
    @staticmethod
    def sma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Simple Moving Average - Legacy wrapper"""
        from ..baseline.sma import SMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = SMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def ema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Exponential Moving Average - Legacy wrapper"""
        from ..baseline.ema import EMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = EMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def smma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Smoothed Moving Average - Legacy wrapper"""
        from ..baseline.smma import SMMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = SMMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def hull_ma(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Hull Moving Average - Legacy wrapper"""
        from ..baseline.hull_ma import HullMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = HullMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: float = 6) -> np.ndarray:
        """Arithmetic Lagrange Moving Average - Legacy wrapper"""
        from ..baseline.alma import ALMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = ALMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period, offset=offset, sigma=sigma)

    @staticmethod
    def jma(prices: np.ndarray, period: int = 14, phase: float = 0) -> np.ndarray:
        """Jurik Moving Average - Legacy wrapper"""
        from ..baseline.jma import JMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = JMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period, phase=phase)

    @staticmethod
    def tema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Triple Exponential Moving Average - Legacy wrapper"""
        from ..baseline.tema import TEMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = TEMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def dema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Double Exponential Moving Average - Legacy wrapper"""
        from ..baseline.dema import DEMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = DEMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def kama(prices: np.ndarray, period: int = 14, fast: int = 2, slow: int = 30) -> np.ndarray:
        """Kaufman Adaptive Moving Average - Legacy wrapper"""
        from ..baseline.kama import KAMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = KAMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period, fast=fast, slow=slow)

    @staticmethod
    def zlema(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Zero Lag Exponential Moving Average - Legacy wrapper"""
        from ..baseline.zlema import ZLEMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = ZLEMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def t3(prices: np.ndarray, period: int = 14, vfactor: float = 0.7) -> np.ndarray:
        """T3 Moving Average - Legacy wrapper"""
        from ..baseline.t3 import T3

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = T3()
        return indicator.calculate(open_p, high, low, close, volume, period=period, vfactor=vfactor)

    @staticmethod
    def vwma(prices: np.ndarray, volume: np.ndarray, period: int = 14) -> np.ndarray:
        """Volume Weighted Moving Average - Legacy wrapper"""
        from ..baseline.vwma import VWMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices

        indicator = VWMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)
