import numpy as np
import pandas as pd
import pytest
from DiscoveryEngine.indicators.library import IndicatorLibrary


def test_atr_vectorized():
    """Verify ATR runs correctly and returns valid values."""
    # Create simple price data
    high = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0, 10.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0, 9.0])
    close = np.array([9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 13.5, 12.5, 11.5, 10.5, 9.5])
    period = 5

    atr = IndicatorLibrary.atr(high, low, close, period)

    # Check shape
    assert len(atr) == len(close)

    # Check first few are NaN (rolling window)
    assert np.isnan(atr[0])
    assert np.isnan(atr[3])
    assert not np.isnan(atr[4])

    # Check subsequent values are NOT NaN
    valid_part = atr[5:]
    assert not np.isnan(valid_part).any(), "ATR produced NaNs in valid region"

    # Check values are positive
    assert atr[5] > 0
    assert not np.isnan(atr[-1])


def test_bb_width_vectorized():
    """Verify Bollinger Bands Width runs correctly."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                       11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    period = 10

    bbw = IndicatorLibrary.bb_width(prices, period)

    # Check shape
    assert len(bbw) == len(prices)

    # Check first few are NaN (rolling window)
    assert np.isnan(bbw[0])
    assert np.isnan(bbw[8])
    assert not np.isnan(bbw[9])

    # Check subsequent values are NOT NaN
    valid_part = bbw[10:]
    assert not np.isnan(valid_part).any(), "BB Width produced NaNs in valid region"

    # Check values are positive (width percentage)
    assert bbw[10] > 0
    assert bbw[-1] > 0


def test_keltner_width_vectorized():
    """Verify Keltner Channel Width runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    close = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0,
                      10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    period = 10

    kw = IndicatorLibrary.keltner_width(high, low, close, period)

    # Check shape
    assert len(kw) == len(close)

    # Check first few are NaN (rolling window)
    assert np.isnan(kw[0])
    assert np.isnan(kw[8])
    assert not np.isnan(kw[9])

    # Check subsequent values are NOT NaN
    valid_part = kw[10:]
    assert not np.isnan(valid_part).any(), "Keltner Width produced NaNs in valid region"

    # Check values are positive
    assert kw[10] > 0
    assert kw[-1] > 0


def test_chaikin_volatility_vectorized():
    """Verify Chaikin Volatility runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 5

    cv = IndicatorLibrary.chaikin_volatility(high, low, period)

    # Check shape
    assert len(cv) == len(high)

    # Check first few are 0 (before period)
    assert cv[0] == 0.0
    assert cv[4] == 0.0

    # Check subsequent values are valid (can be negative for Chaikin)
    assert not np.isnan(cv[5])

    # Check values are float
    assert isinstance(cv[-1], (float, np.floating))


def test_historical_volatility_vectorized():
    """Verify Historical Volatility runs correctly."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0,
                       10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0])
    period = 10

    hv = IndicatorLibrary.historical_volatility(prices, period)

    # Check shape
    assert len(hv) == len(prices)

    # Check first few are NaN (rolling window)
    assert np.isnan(hv[0])
    assert np.isnan(hv[8])
    assert not np.isnan(hv[9])

    # Check subsequent values are NOT NaN
    valid_part = hv[10:]
    assert not np.isnan(valid_part).any(), "Historical Volatility produced NaNs in valid region"

    # Check values are positive (volatility)
    assert hv[10] > 0
    assert hv[-1] > 0


def test_ulcer_index_vectorized():
    """Verify Ulcer Index runs correctly."""
    prices = np.array([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 14.0, 13.0, 12.0, 11.0,
                       10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0,
                       21.0, 22.0, 23.0, 24.0, 25.0])
    period = 10

    ui = IndicatorLibrary.ulcer_index(prices, period)

    # Check shape
    assert len(ui) == len(prices)

    # Ulcer Index uses two rolling windows (max then mean), so first valid is at 2*period-2
    assert np.isnan(ui[0])
    assert np.isnan(ui[17])
    assert not np.isnan(ui[18])

    # Check subsequent values are NOT NaN
    valid_part = ui[19:]
    assert not np.isnan(valid_part).any(), "Ulcer Index produced NaNs in valid region"

    # Check values are non-negative (sqrt of squared values)
    assert ui[19] >= 0
    assert ui[-1] >= 0


def test_mass_index_vectorized():
    """Verify Mass Index runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0,
                     21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0,
                    19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0])
    period = 10

    mi = IndicatorLibrary.mass_index(high, low, period)

    # Check shape
    assert len(mi) == len(high)

    # Check first few are NaN (rolling window + EMA warmup)
    assert np.isnan(mi[0])
    assert np.isnan(mi[8])
    assert not np.isnan(mi[9])

    # Check subsequent values are NOT NaN
    valid_part = mi[10:]
    assert not np.isnan(valid_part).any(), "Mass Index produced NaNs in valid region"

    # Check values are positive
    assert mi[10] > 0
    assert mi[-1] > 0


def test_donchian_width_vectorized():
    """Verify Donchian Channel Width runs correctly."""
    high = np.array([11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 15.0, 14.0, 13.0, 12.0,
                     11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0])
    low = np.array([9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 13.0, 12.0, 11.0, 10.0,
                    9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0])
    period = 10

    dw = IndicatorLibrary.donchian_width(high, low, period)

    # Check shape
    assert len(dw) == len(high)

    # Check first few are NaN (rolling window)
    assert np.isnan(dw[0])
    assert np.isnan(dw[8])
    assert not np.isnan(dw[9])

    # Check subsequent values are NOT NaN
    valid_part = dw[10:]
    assert not np.isnan(valid_part).any(), "Donchian Width produced NaNs in valid region"

    # Check values are positive (width percentage)
    assert dw[10] > 0
    assert dw[-1] > 0
