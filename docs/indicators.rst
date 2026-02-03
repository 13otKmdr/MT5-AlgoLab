Indicators API Reference
========================

This section provides comprehensive documentation for all ported MT5 indicators integrated into the DiscoveryEngine.

.. toctree::
   :maxdepth: 2

Indicator Categories
====================

Baseline Indicators
-------------------

Baseline indicators are trend filters that identify the overall market direction.

.. automodule:: DiscoveryEngine.indicators.baseline
   :members:
   :undoc-members:
   :show-inheritance:

Trigger Indicators
------------------

Trigger indicators generate entry signals based on momentum and price action.

.. automodule:: DiscoveryEngine.indicators.trigger
   :members:
   :undoc-members:
   :show-inheritance:

Volume Indicators
-----------------

Volume and volatility indicators measure market activity and price volatility.

.. automodule:: DiscoveryEngine.indicators.volume
   :members:
   :undoc-members:
   :show-inheritance:

Pilot Indicators
----------------

Pilot indicators are reference implementations used for transpiler validation.

.. automodule:: DiscoveryEngine.indicators.pilot
   :members:
   :undoc-members:
   :show-inheritance:

Base Indicator Class
====================

All indicators inherit from the BaseIndicator class.

BaseIndicator
-------------

.. autoclass:: DiscoveryEngine.indicators.base.BaseIndicator
   :members:
   :undoc-members:
   :show-inheritance:

Indicator Registry
==================

The IndicatorRegistry manages indicator discovery and loading.

IndicatorRegistry
-----------------

.. autoclass:: DiscoveryEngine.indicators.registry.IndicatorRegistry
   :members:
   :undoc-members:
   :show-inheritance:

Usage Examples
==============

Basic Indicator Usage
---------------------

Here's how to use an indicator directly:

.. code-block:: python

   import numpy as np
   from DiscoveryEngine.indicators.baseline import ALMA

   # Create indicator instance
   alma = ALMA()

   # Sample OHLCV data
   open_p = np.array([1.0, 1.1, 1.2, 1.3, 1.4, 1.5])
   high = np.array([1.1, 1.2, 1.3, 1.4, 1.5, 1.6])
   low = np.array([0.9, 1.0, 1.1, 1.2, 1.3, 1.4])
   close = np.array([1.0, 1.1, 1.2, 1.3, 1.4, 1.5])
   volume = np.array([100, 110, 120, 130, 140, 150])

   # Calculate indicator values
   result = alma.calculate(open_p, high, low, close, volume, period=9, offset=0.85, sigma=6)

   print(result)

Using the Indicator Registry
-----------------------------

The IndicatorRegistry provides dynamic indicator loading:

.. code-block:: python

   from DiscoveryEngine.indicators import IndicatorRegistry

   # Load all indicators
   IndicatorRegistry.load_all()

   # List available indicators
   indicators = IndicatorRegistry.list_indicators()
   print(f"Available indicators: {len(indicators)}")

   # Get specific indicator
   alma = IndicatorRegistry.get_indicator('ALMA')
   print(f"Indicator type: {alma.type}")

Custom Indicator Development
-----------------------------

To create a custom indicator:

.. code-block:: python

   from DiscoveryEngine.indicators.base import BaseIndicator
   import numpy as np

   class CustomIndicator(BaseIndicator):
       @property
       def name(self):
           return "CustomIndicator"

       @property
       def type(self):
           return "baseline"

       def calculate(self, open_p, high, low, close, volume, **kwargs):
           # Implement indicator logic here
           period = kwargs.get('period', 14)

           # Initialize result array with NaN
           result = np.full_like(close, np.nan)

           # Calculate indicator values
           # ... (implementation logic)

           return result

Indicator Types
===============

Indicators are categorized into four types:

* **baseline**: Trend filters (e.g., ALMA, EMA, HMA, Supertrend)
* **trigger**: Entry signals (e.g., RSI, CCI, Stochastic, Momentum)
* **confirmation**: Confirmation signals (e.g., MACD, Aroon)
* **volume**: Volume/volatility filters (e.g., ATR, OBV, MFI)

.. warning::

   **RSI EXCLUSION**: Do NOT use RSI as a Trigger or Exit indicator. It generates zero-trade strategies in the current implementation. See `directives/DO_NOT_USE_RSI.md` for details.

Testing Indicators
==================

All indicators are tested with comprehensive test suites:

* Unit tests for individual indicators
* Floating-point precision testing using `numpy.testing.assert_allclose()`
* Edge case coverage (insufficient data, NaN values, empty arrays)
* Integration tests with DiscoveryEngine workflows

Run indicator tests:

.. code-block:: bash

   # Run all indicator tests
   pytest tests/indicators/ -v

   # Run specific indicator category
   pytest tests/indicators/baseline/ -v

   # Run with coverage
   pytest tests/indicators/ --cov=DiscoveryEngine/indicators --cov-report=term-missing
