from .base import BaseIndicator

import numpy as np
import pandas as pd

class IndicatorLibrary:
    # ========== Trend Indicators ==========

    @staticmethod
    def alma(prices: np.ndarray, period: int = 9, offset: float = 0.85, sigma: float = 6) -> np.ndarray:
        """Arnaud Legoux Moving Average - Legacy wrapper for optimized implementation"""
        from .baseline.alma import ALMA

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
        """Jurik Moving Average - Legacy wrapper for optimized implementation"""
        from .baseline.jma import JMA

        # Generate synthetic OHLCV data from prices array
        open_p = prices
        high = prices
        low = prices
        close = prices
        volume = np.ones_like(prices)

        indicator = JMA()
        return indicator.calculate(open_p, high, low, close, volume, period=period)

    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """Average True Range"""
        tr1 = high - low
        tr2 = np.abs(high - np.roll(close, 1))
        tr3 = np.abs(low - np.roll(close, 1))
        tr = np.maximum(tr1, np.maximum(tr2, tr3))
        return pd.Series(tr).rolling(period).mean().values
