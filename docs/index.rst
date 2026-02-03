MT5-AlgoLab Discovery Engine Documentation
==========================================

Welcome to the MT5-AlgoLab Discovery Engine documentation. This system provides automated trading strategy discovery and backtesting for NNFX (No Nonsense Forex) strategies using MetaTrader 5.

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   indicators
   trend
   momentum
   volatility
   volume

Overview
========

The MT5-AlgoLab Discovery Engine is a Python-based system that:

* Discovers trading signals through 4-stage analysis (Trigger, Confirmation, Baseline, Volume)
* Ports MT5 indicators to pure Python implementations
* Tests indicator combinations for robustness
* Simulates trades with exit optimization
* Validates strategies using IS/OS analysis and Monte Carlo testing

Architecture
------------

The system consists of three main components:

* **DiscoveryEngine**: Signal discovery through indicator combination testing
* **StrategyFactory**: Trade simulation with exit optimization
* **Transpiler Tools**: Semi-automated MT5 to Python indicator conversion

Quick Start
-----------

Installation
~~~~~~~~~~~~

.. code-block:: bash

   pip install -r requirements.txt

Running Discovery
~~~~~~~~~~~~~~~~~

.. code-block:: bash

   # Run discovery for crypto symbols (all timeframes)
   python execution/run_discovery.py --category crypto

   # Run discovery for specific timeframe
   python execution/run_discovery.py --category crypto --timeframe H1

   # Run discovery with Strategy Factory backtest
   python execution/run_discovery.py --category crypto --run-backtest

Health Check
~~~~~~~~~~~~

.. code-block:: bash

   python DiscoveryEngine/health_check.py

Documentation Structure
=======================

This documentation provides:

* **API Reference**: Complete documentation for all ported indicators
* **Architecture Guides**: System design and integration patterns
* **Migration Guides**: Instructions for porting MT5 indicators to Python
* **Testing Documentation**: Coverage requirements and testing patterns

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
