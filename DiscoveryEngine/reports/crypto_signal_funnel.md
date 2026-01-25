# Discovery Engine Signal Funnel Analysis: Crypto (BTCF26.sim)

This report tracks the signal attrition through the 4-stage NNFX discovery pipeline.

## H1 Timeframe (Hourly)
**Status:** High Activity, Low Robustness
- **Trigger (Momentum 20)**: 177 signals (Win Rate: 49.1%, Score: 0.58)
- **Confirmation (ADX 12)**: 92 signals (Win Rate: 55.4%, Score: 1.16)
  - *Filtering Impact*: Removed 48% of signals, improved WR by +6.3%.
- **Baseline (SMA 200)**: 43 signals (Win Rate: 53.5%, Score: 1.81)
  - *Filtering Impact*: Removed 53% of remaining signals, WR dropped slightly (-1.9%).
- **Volume (WAE 200)**: 44 signals (Win Rate: 54.5%, Score: 1.69)
  - *Filtering Impact*: Negligible.

## H4 Timeframe (4-Hour)
**Status:** Overfit to Small Sample
- **Trigger (TRIX 16)**: 12 signals (Win Rate: 58.3%, Score: 3.23)
  - *Issue*: Starting count is too low for statistical significance.
- **Confirmation (ADX 12)**: 4 signals (Win Rate: 75.0%, Score: 8.27)
- **Baseline (SMA 100)**: 2 signals (Win Rate: 100.0%, Score: 10.84)
  - *Issue*: 100% win rate on 2 trades is a red flag for overfitting.
- **Volume (WAE 100)**: 2 signals (Win Rate: 100.0%, Score: 10.84)

## D1 Timeframe (Daily)
**Status:** Failed (Zero Signals)
- **Trigger (CCI 28)**: 4 signals (Win Rate: 75.0%, Score: 10.16)
- **Confirmation (ADX 20)**: 1 signal (Win Rate: 100.0%, Score: 37.68)
- **Baseline (EMA 50)**: 1 signal (Win Rate: 100.0%, Score: 37.68)
- **Volume (WAE 100)**: 0 signals (Win Rate: 0.0%, Score: 0.00)
  - *Result*: The pipeline filtered out every possible trade.

## Conclusion & Recommendations
1. **Sample Size Issue**: H4 and D1 triggers are too restrictive. A minimum of 30-50 signals at the Trigger stage is recommended to ensure robust downstream filtering.
2. **Strategy Adjustment**: 
   - Relax Trigger parameters for Crypto (higher volatility requires different tuning).
   - Enforce `min_signals` constraint in Discovery Engine.
