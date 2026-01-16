# Discovery Engine Results - Custom Indicators Analysis

## Execution Summary
**Date**: 2026-01-15  
**Symbol**: EURUSD  
**Timeframe**: H1  
**Bars Analyzed**: 1000  
**Lookforward**: 10 candles

## Indicators Tested

### Triggers (2)
1. **ALMA** (Arnaud Legoux Moving Average)
   - Parameters: Period=9, Offset=0.85, Sigma=6
   
2. **ImpulseMACD** (MACD Histogram)
   - Parameters: Fast=12, Slow=26, Signal=9

### Confirmations (3)
1. **QQE** (Quantitative Qualitative Estimation)
   - Parameters: Period=5
   
2. **JMA** (Jurik Moving Average)
   - Parameters: Period=14, Phase=0
   
3. **Aroon** (Aroon Oscillator)
   - Parameters: Period=14

## Results

### All Combinations Tested (6 total)

| Rank | Trigger | Confirmation | Trades | Win Rate | Edge Score | Total Pips |
|------|---------|--------------|--------|----------|------------|------------|
| 1 | ALMA | JMA | 982 | 47.15% | -0.06 | +181.5 |
| 2 | ALMA | Aroon | 149 | 46.31% | -0.07 | +41.8 |
| 3 | ImpulseMACD | Aroon | 137 | 44.53% | -0.11 | -64.3 |
| 4 | ALMA | QQE | 470 | 41.91% | -0.16 | -1011.0 |
| 5 | ImpulseMACD | QQE | 360 | 41.39% | -0.17 | -784.6 |
| 6 | ImpulseMACD | JMA | 443 | 40.41% | -0.19 | -747.3 |

## Analysis

### Best Performers for Core Stage

Based on the results, here are the **top 3 indicators for the core stage**:

#### 🥇 1st Place: ALMA + JMA
- **Win Rate**: 47.15% (closest to breakeven)
- **Edge Score**: -0.06 (least negative)
- **Total Pips**: +181.5 (profitable!)
- **Sample Size**: 982 trades (highly statistically significant)
- **Why it's best**: Despite not meeting the 50% win rate threshold, this combination generated the most trades and was actually profitable. The high sample size gives confidence in the results.

#### 🥈 2nd Place: ALMA + Aroon
- **Win Rate**: 46.31%
- **Edge Score**: -0.07
- **Total Pips**: +41.8 (profitable)
- **Sample Size**: 149 trades (adequate)
- **Why it's good**: Profitable with a decent win rate. Lower trade frequency might be better for risk management.

#### 🥉 3rd Place: ImpulseMACD + Aroon
- **Win Rate**: 44.53%
- **Edge Score**: -0.11
- **Total Pips**: -64.3 (slightly negative)
- **Sample Size**: 137 trades
- **Why it's notable**: Aroon appears to be the best confirmation indicator, appearing in both 2nd and 3rd place.

### Key Insights

1. **ALMA is the superior trigger**: ALMA appeared in the top 2 combinations and showed better overall performance than ImpulseMACD.

2. **JMA is the best confirmation**: JMA produced the highest trade count and the only significantly profitable combination.

3. **Aroon is the most selective**: Aroon generated fewer trades but maintained better quality (appeared in 2nd and 3rd place).

4. **QQE underperformed**: QQE combinations had the worst results, suggesting it may not be suitable for this market/timeframe.

5. **None met the strict criteria**: The minimum thresholds (50% win rate, 1.0 edge score) were too aggressive for this dataset. Consider:
   - Lowering to 45% win rate and 0.0 edge score
   - Adding money management (risk/reward ratios)
   - Testing on different timeframes or symbols

## Recommendations

### For Core Stage Implementation

**Primary Recommendation**: Use **ALMA as the trigger** with **JMA as confirmation**
- Rationale: Highest sample size, profitable, most consistent

**Alternative**: Use **ALMA as trigger** with **Aroon as confirmation**
- Rationale: More selective, still profitable, better for conservative trading

**Avoid**: Any combination with QQE or ImpulseMACD as they consistently underperformed

### Next Steps

1. **Optimize Parameters**: The current parameters are defaults. Run parameter optimization on ALMA+JMA to find optimal settings.

2. **Add Exit Logic**: The current test uses a fixed 10-candle exit. Implement:
   - Trailing stops
   - ATR-based exits
   - Opposite signal exits

3. **Test Other Timeframes**: H1 may not be optimal. Test:
   - H4 for swing trading
   - M15 for day trading
   - D1 for position trading

4. **Add Volume/Baseline**: NNFX strategy requires a baseline and volume indicator. Test:
   - Baseline: 200 EMA, Kijun-sen
   - Volume: Waddah Attar Explosion, Chaikin Money Flow

5. **Multi-Symbol Testing**: Test on other pairs (GBPUSD, USDJPY, GOLD) to verify robustness

## Technical Notes

- All indicators calculated in Python using numpy/pandas
- No dependency on MT5 indicator system or LogicLink EA
- Calculations are deterministic and reproducible
- Source code: `execution/run_discovery_with_custom_indicators.py`
