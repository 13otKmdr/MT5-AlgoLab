//+------------------------------------------------------------------+
//|                                          indicators_library.mqh |
//|                                   MT5-AlgoLab Indicators Library |
//|                     Comprehensive Custom Indicators for MQL5     |
//+------------------------------------------------------------------+
#property copyright "MT5-AlgoLab"
#property version   "1.00"
#property strict

#ifndef INDICATORS_LIBRARY_MQH
#define INDICATORS_LIBRARY_MQH

//+------------------------------------------------------------------+
//| Array Helper Functions                                            |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| Copy array segment                                                |
//+------------------------------------------------------------------+
bool ArrayCopySegment(const double &source[], double &dest[], int start, int count)
{
   if(start < 0 || count <= 0 || start + count > ArraySize(source))
      return false;

   ArrayResize(dest, count);
   for(int i = 0; i < count; i++)
   {
      dest[i] = source[start + i];
   }
   return true;
}

//+------------------------------------------------------------------+
//| Calculate array sum                                               |
//+------------------------------------------------------------------+
double ArraySum(const double &array[], int start = 0, int count = -1)
{
   int size = ArraySize(array);
   if(count < 0) count = size - start;
   if(start < 0 || start >= size || count <= 0) return 0.0;

   double sum = 0.0;
   int end = MathMin(start + count, size);
   for(int i = start; i < end; i++)
   {
      sum += array[i];
   }
   return sum;
}

//+------------------------------------------------------------------+
//| Calculate array mean                                              |
//+------------------------------------------------------------------+
double ArrayMean(const double &array[], int start = 0, int count = -1)
{
   int size = ArraySize(array);
   if(count < 0) count = size - start;
   if(count <= 0) return 0.0;

   return ArraySum(array, start, count) / count;
}

//+------------------------------------------------------------------+
//| Calculate array standard deviation                                |
//+------------------------------------------------------------------+
double ArrayStdDev(const double &array[], int start = 0, int count = -1)
{
   int size = ArraySize(array);
   if(count < 0) count = size - start;
   if(count <= 1) return 0.0;

   double mean = ArrayMean(array, start, count);
   double sum_sq = 0.0;
   int end = MathMin(start + count, size);

   for(int i = start; i < end; i++)
   {
      double diff = array[i] - mean;
      sum_sq += diff * diff;
   }

   return MathSqrt(sum_sq / count);
}

//+------------------------------------------------------------------+
//| Find array maximum value                                          |
//+------------------------------------------------------------------+
double ArrayMax(const double &array[], int start = 0, int count = -1)
{
   int size = ArraySize(array);
   if(count < 0) count = size - start;
   if(start < 0 || start >= size || count <= 0) return 0.0;

   double max_val = array[start];
   int end = MathMin(start + count, size);

   for(int i = start + 1; i < end; i++)
   {
      if(array[i] > max_val)
         max_val = array[i];
   }
   return max_val;
}

//+------------------------------------------------------------------+
//| Find array minimum value                                          |
//+------------------------------------------------------------------+
double ArrayMin(const double &array[], int start = 0, int count = -1)
{
   int size = ArraySize(array);
   if(count < 0) count = size - start;
   if(start < 0 || start >= size || count <= 0) return 0.0;

   double min_val = array[start];
   int end = MathMin(start + count, size);

   for(int i = start + 1; i < end; i++)
   {
      if(array[i] < min_val)
         min_val = array[i];
   }
   return min_val;
}

//+------------------------------------------------------------------+
//| VOLATILITY INDICATORS                                             |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| Average True Range (ATR) - Wilder Smoothing                        |
//+------------------------------------------------------------------+
bool CalculateATR(const double &high[], const double &low[], const double &close[],
                  int period, double &atr_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(atr_buffer, size);
   ArrayInitialize(atr_buffer, 0.0);

   // Calculate True Range for each bar
   double tr[];
   ArrayResize(tr, size);

   for(int i = 0; i < size; i++)
   {
      if(i == 0)
      {
         tr[i] = high[i] - low[i];
      }
      else
      {
         double tr1 = high[i] - low[i];
         double tr2 = MathAbs(high[i] - close[i-1]);
         double tr3 = MathAbs(low[i] - close[i-1]);
         tr[i] = MathMax(tr1, MathMax(tr2, tr3));
      }
   }

   // Calculate ATR using Wilder's smoothing method
   // First ATR value is SMA of first 'period' TR values
   double sum = 0.0;
   for(int i = 0; i < period; i++)
   {
      sum += tr[i];
   }
   atr_buffer[period - 1] = sum / period;

   // Subsequent ATR values use Wilder smoothing:
   // ATR[i] = ((period - 1) * ATR[i-1] + TR[i]) / period
   for(int i = period; i < size; i++)
   {
      atr_buffer[i] = ((period - 1.0) * atr_buffer[i - 1] + tr[i]) / period;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Bollinger Bands Width - Full Implementation                        |
//+------------------------------------------------------------------+
bool CalculateBBWidth(const double &prices[], int period, double std_dev_multiplier,
                      double &bb_width[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(bb_width, size);
   ArrayInitialize(bb_width, 0.0);

   // Calculate SMA
   double sma[];
   if(!CalculateSMA(prices, period, sma))
      return false;

   // Calculate Bollinger Bands Width
   for(int i = period - 1; i < size; i++)
   {
      // Calculate standard deviation over the period
      double std = ArrayStdDev(prices, i - period + 1, period);

      // Upper = SMA + (std_dev_multiplier * std)
      double upper = sma[i] + (std_dev_multiplier * std);

      // Lower = SMA - (std_dev_multiplier * std)
      double lower = sma[i] - (std_dev_multiplier * std);

      // Width = (Upper - Lower) / SMA * 100
      if(sma[i] != 0.0)
         bb_width[i] = (upper - lower) / sma[i] * 100.0;
      else
         bb_width[i] = 0.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Keltner Channel Width - Full Implementation                        |
//+------------------------------------------------------------------+
bool CalculateKeltnerWidth(const double &high[], const double &low[],
                          const double &close[], int period, double &keltner_width[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(keltner_width, size);
   ArrayInitialize(keltner_width, 0.0);

   // Calculate EMA of close
   double ema[];
   if(!CalculateEMA(close, period, ema))
      return false;

   // Calculate ATR
   double atr[];
   if(!CalculateATR(high, low, close, period, atr))
      return false;

   // Calculate Keltner Channel Width
   for(int i = period - 1; i < size; i++)
   {
      // Multiplier is fixed at 2.0 (as per Python implementation)
      double multiplier = 2.0;

      // Upper = EMA + (multiplier * ATR)
      double upper = ema[i] + (multiplier * atr[i]);

      // Lower = EMA - (multiplier * ATR)
      double lower = ema[i] - (multiplier * atr[i]);

      // Width = (Upper - Lower) / EMA * 100
      if(ema[i] != 0.0)
         keltner_width[i] = (upper - lower) / ema[i] * 100.0;
      else
         keltner_width[i] = 0.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Donchian Channel Width - Full Implementation                       |
//+------------------------------------------------------------------+
bool CalculateDonchianWidth(const double &high[], const double &low[],
                           int period, double &donchian_width[])
{
   int size = ArraySize(high);
   if(size < period || period <= 0)
      return false;

   ArrayResize(donchian_width, size);
   ArrayInitialize(donchian_width, 0.0);

   for(int i = period - 1; i < size; i++)
   {
      // Upper = Highest High over period
      double upper = ArrayMax(high, i - period + 1, period);

      // Lower = Lowest Low over period
      double lower = ArrayMin(low, i - period + 1, period);

      // Middle = (Upper + Lower) / 2
      double middle = (upper + lower) / 2.0;

      // Width = (Upper - Lower) / Middle * 100
      if(middle != 0.0)
         donchian_width[i] = (upper - lower) / middle * 100.0;
      else
         donchian_width[i] = 0.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| TREND INDICATORS                                                  |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| Simple Moving Average                                             |
//+------------------------------------------------------------------+
bool CalculateSMA(const double &prices[], int period, double &sma_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(sma_buffer, size);
   ArrayInitialize(sma_buffer, 0.0);

   for(int i = period - 1; i < size; i++)
   {
      double sum = 0.0;
      for(int j = 0; j < period; j++)
      {
         sum += prices[i - j];
      }
      sma_buffer[i] = sum / period;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Exponential Moving Average                                        |
//+------------------------------------------------------------------+
bool CalculateEMA(const double &prices[], int period, double &ema_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(ema_buffer, size);
   ArrayInitialize(ema_buffer, 0.0);

   double multiplier = 2.0 / (period + 1.0);

   // Initialize with first price
   ema_buffer[0] = prices[0];

   // Calculate EMA for each bar
   for(int i = 1; i < size; i++)
   {
      ema_buffer[i] = multiplier * prices[i] + (1.0 - multiplier) * ema_buffer[i - 1];
   }

   return true;
}

//+------------------------------------------------------------------+
//| Weighted Moving Average (Helper Function)                         |
//+------------------------------------------------------------------+
bool CalculateWMA(const double &prices[], int period, double &wma_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(wma_buffer, size);
   ArrayInitialize(wma_buffer, 0.0);

   // Calculate weight sum: 1 + 2 + 3 + ... + period
   double weight_sum = period * (period + 1.0) / 2.0;

   for(int i = period - 1; i < size; i++)
   {
      double weighted_sum = 0.0;
      for(int j = 0; j < period; j++)
      {
         weighted_sum += prices[i - j] * (period - j);
      }
      wma_buffer[i] = weighted_sum / weight_sum;
   }

   return true;
}

//+------------------------------------------------------------------+
//| ALMA (Arnaud Legoux Moving Average)                               |
//+------------------------------------------------------------------+
bool CalculateALMA(const double &prices[], int period, double offset,
                   int sigma, double &alma_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0 || sigma <= 0)
      return false;

   ArrayResize(alma_buffer, size);
   ArrayInitialize(alma_buffer, 0.0);

   // Calculate Gaussian weights
   double m = offset * (period - 1);
   double s = period / (double)sigma;

   double weights[];
   ArrayResize(weights, period);

   double weight_sum = 0.0;
   for(int i = 0; i < period; i++)
   {
      weights[i] = MathExp(-((i - m) * (i - m)) / (2.0 * s * s));
      weight_sum += weights[i];
   }

   // Normalize weights
   for(int i = 0; i < period; i++)
   {
      weights[i] /= weight_sum;
   }

   // Calculate ALMA
   for(int i = period - 1; i < size; i++)
   {
      double alma_value = 0.0;
      for(int j = 0; j < period; j++)
      {
         alma_value += prices[i - period + 1 + j] * weights[j];
      }
      alma_buffer[i] = alma_value;
   }

   return true;
}

//+------------------------------------------------------------------+
//| JMA (Jurik Moving Average - Simplified)                           |
//+------------------------------------------------------------------+
bool CalculateJMA(const double &prices[], int period, int phase, double &jma_buffer[])
{
   int size = ArraySize(prices);
   if(size <= 0 || period <= 0)
      return false;

   ArrayResize(jma_buffer, size);
   ArrayInitialize(jma_buffer, 0.0);

   double alpha = 2.0 / (period + 1.0);

   // Initialize with first price
   jma_buffer[0] = prices[0];

   // Simplified JMA using EMA-like smoothing
   for(int i = 1; i < size; i++)
   {
      jma_buffer[i] = alpha * prices[i] + (1.0 - alpha) * jma_buffer[i - 1];
   }

   return true;
}

//+------------------------------------------------------------------+
//| TEMA (Triple Exponential Moving Average)                          |
//+------------------------------------------------------------------+
bool CalculateTEMA(const double &prices[], int period, double &tema_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(tema_buffer, size);
   ArrayInitialize(tema_buffer, 0.0);

   // Calculate three levels of EMA
   double ema1[], ema2[], ema3[];

   if(!CalculateEMA(prices, period, ema1))
      return false;

   if(!CalculateEMA(ema1, period, ema2))
      return false;

   if(!CalculateEMA(ema2, period, ema3))
      return false;

   // TEMA = 3*EMA1 - 3*EMA2 + EMA3
   for(int i = 0; i < size; i++)
   {
      tema_buffer[i] = 3.0 * ema1[i] - 3.0 * ema2[i] + ema3[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| DEMA (Double Exponential Moving Average)                          |
//+------------------------------------------------------------------+
bool CalculateDEMA(const double &prices[], int period, double &dema_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(dema_buffer, size);
   ArrayInitialize(dema_buffer, 0.0);

   // Calculate two levels of EMA
   double ema1[], ema2[];

   if(!CalculateEMA(prices, period, ema1))
      return false;

   if(!CalculateEMA(ema1, period, ema2))
      return false;

   // DEMA = 2*EMA1 - EMA2
   for(int i = 0; i < size; i++)
   {
      dema_buffer[i] = 2.0 * ema1[i] - ema2[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| KAMA (Kaufman Adaptive Moving Average)                            |
//+------------------------------------------------------------------+
bool CalculateKAMA(const double &prices[], int period, int fast, int slow,
                   double &kama_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(kama_buffer, size);
   ArrayInitialize(kama_buffer, 0.0);

   // Calculate Efficiency Ratio (ER)
   double er[];
   ArrayResize(er, size);
   ArrayInitialize(er, 0.0);

   for(int i = period; i < size; i++)
   {
      // Change = abs(price[i] - price[i-period])
      double change = MathAbs(prices[i] - prices[i - period]);

      // Volatility = sum of absolute price changes over period
      double volatility = 0.0;
      for(int j = 0; j < period; j++)
      {
         volatility += MathAbs(prices[i - j] - prices[i - j - 1]);
      }

      if(volatility != 0.0)
         er[i] = change / volatility;
   }

   // Calculate Smoothing Constant (SC)
   double fastest = 2.0 / (fast + 1.0);
   double slowest = 2.0 / (slow + 1.0);

   double sc[];
   ArrayResize(sc, size);
   ArrayInitialize(sc, 0.0);

   for(int i = 0; i < size; i++)
   {
      double temp = er[i] * (fastest - slowest) + slowest;
      sc[i] = temp * temp;
   }

   // Calculate KAMA
   kama_buffer[0] = prices[0];

   for(int i = 1; i < size; i++)
   {
      kama_buffer[i] = kama_buffer[i - 1] + sc[i] * (prices[i] - kama_buffer[i - 1]);
   }

   return true;
}

//+------------------------------------------------------------------+
//| Hull Moving Average                                               |
//+------------------------------------------------------------------+
bool CalculateHullMA(const double &prices[], int period, double &hma_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(hma_buffer, size);
   ArrayInitialize(hma_buffer, 0.0);

   int half_period = (int)(period / 2);
   int sqrt_period = (int)MathSqrt(period);

   // Calculate WMA with half period
   double wma_half[];
   if(!CalculateWMA(prices, half_period, wma_half))
      return false;

   // Calculate WMA with full period
   double wma_full[];
   if(!CalculateWMA(prices, period, wma_full))
      return false;

   // Calculate raw HMA: 2*WMA(n/2) - WMA(n)
   double raw_hma[];
   ArrayResize(raw_hma, size);
   ArrayInitialize(raw_hma, 0.0);

   for(int i = 0; i < size; i++)
   {
      raw_hma[i] = 2.0 * wma_half[i] - wma_full[i];
   }

   // Calculate final HMA: WMA(raw_hma, sqrt(period))
   if(!CalculateWMA(raw_hma, sqrt_period, hma_buffer))
      return false;

   return true;
}

//+------------------------------------------------------------------+
//| ZLEMA (Zero Lag Exponential Moving Average)                       |
//+------------------------------------------------------------------+
bool CalculateZLEMA(const double &prices[], int period, double &zlema_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(zlema_buffer, size);
   ArrayInitialize(zlema_buffer, 0.0);

   int lag = (int)((period - 1) / 2);

   // Create lag-adjusted data: 2*price - price[lag]
   double data[];
   ArrayResize(data, size);
   ArrayInitialize(data, 0.0);

   for(int i = 0; i < size; i++)
   {
      if(i >= lag)
         data[i] = 2.0 * prices[i] - prices[i - lag];
      else
         data[i] = prices[i];
   }

   // Apply EMA to lag-adjusted data
   if(!CalculateEMA(data, period, zlema_buffer))
      return false;

   return true;
}

//+------------------------------------------------------------------+
//| MOMENTUM INDICATORS                                               |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| RSI (Relative Strength Index) - Uses Wilder Smoothing             |
//+------------------------------------------------------------------+
bool CalculateRSI(const double &prices[], int period, double &rsi_buffer[])
{
   int size = ArraySize(prices);
   if(size < period + 1 || period <= 0)
      return false;

   ArrayResize(rsi_buffer, size);
   ArrayInitialize(rsi_buffer, 0.0);

   // Calculate price changes (delta)
   double delta[];
   ArrayResize(delta, size);
   delta[0] = 0.0;

   for(int i = 1; i < size; i++)
   {
      delta[i] = prices[i] - prices[i - 1];
   }

   // Separate gains and losses
   double gain[], loss[];
   ArrayResize(gain, size);
   ArrayResize(loss, size);
   ArrayInitialize(gain, 0.0);
   ArrayInitialize(loss, 0.0);

   for(int i = 0; i < size; i++)
   {
      if(delta[i] > 0)
         gain[i] = delta[i];
      else
         loss[i] = -delta[i];
   }

   // Calculate average gain and average loss using SMA
   double avg_gain[], avg_loss[];
   ArrayResize(avg_gain, size);
   ArrayResize(avg_loss, size);
   ArrayInitialize(avg_gain, 0.0);
   ArrayInitialize(avg_loss, 0.0);

   for(int i = period; i < size; i++)
   {
      double sum_gain = 0.0;
      double sum_loss = 0.0;

      for(int j = 0; j < period; j++)
      {
         sum_gain += gain[i - j];
         sum_loss += loss[i - j];
      }

      avg_gain[i] = sum_gain / period;
      avg_loss[i] = sum_loss / period;
   }

   // Calculate RSI
   for(int i = period; i < size; i++)
   {
      double rs;
      if(avg_loss[i] != 0.0)
         rs = avg_gain[i] / avg_loss[i];
      else
         rs = 0.0;

      rsi_buffer[i] = 100.0 - (100.0 / (1.0 + rs));
   }

   return true;
}

//+------------------------------------------------------------------+
//| Stochastic Oscillator %K                                          |
//+------------------------------------------------------------------+
bool CalculateStochastic(const double &high[], const double &low[],
                        const double &close[], int k_period,
                        double &stoch_buffer[])
{
   int size = ArraySize(close);
   if(size < k_period || k_period <= 0)
      return false;

   ArrayResize(stoch_buffer, size);
   ArrayInitialize(stoch_buffer, 0.0);

   for(int i = k_period - 1; i < size; i++)
   {
      // Find highest high and lowest low over k_period
      double highest_high = ArrayMax(high, i - k_period + 1, k_period);
      double lowest_low = ArrayMin(low, i - k_period + 1, k_period);

      // Calculate %K
      double denominator = highest_high - lowest_low;

      if(denominator != 0.0)
         stoch_buffer[i] = (close[i] - lowest_low) * 100.0 / denominator;
      else
         stoch_buffer[i] = 50.0; // Default value when range is zero
   }

   return true;
}

//+------------------------------------------------------------------+
//| CCI (Commodity Channel Index)                                     |
//+------------------------------------------------------------------+
bool CalculateCCI(const double &high[], const double &low[],
                  const double &close[], int period, double &cci_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(cci_buffer, size);
   ArrayInitialize(cci_buffer, 0.0);

   // Calculate typical price
   double typical_price[];
   ArrayResize(typical_price, size);

   for(int i = 0; i < size; i++)
   {
      typical_price[i] = (high[i] + low[i] + close[i]) / 3.0;
   }

   // Calculate SMA of typical price
   double sma[];
   if(!CalculateSMA(typical_price, period, sma))
      return false;

   // Calculate CCI
   for(int i = period - 1; i < size; i++)
   {
      // Calculate mean deviation
      double mean_dev = 0.0;
      for(int j = 0; j < period; j++)
      {
         mean_dev += MathAbs(typical_price[i - j] - sma[i]);
      }
      mean_dev /= period;

      if(mean_dev != 0.0)
         cci_buffer[i] = (typical_price[i] - sma[i]) / (0.015 * mean_dev);
   }

   return true;
}

//+------------------------------------------------------------------+
//| Williams %R                                                        |
//+------------------------------------------------------------------+
bool CalculateWilliamsR(const double &high[], const double &low[],
                        const double &close[], int period,
                        double &williams_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(williams_buffer, size);
   ArrayInitialize(williams_buffer, 0.0);

   for(int i = period - 1; i < size; i++)
   {
      // Find highest high and lowest low over period
      double highest_high = ArrayMax(high, i - period + 1, period);
      double lowest_low = ArrayMin(low, i - period + 1, period);

      // Calculate Williams %R
      double denominator = highest_high - lowest_low;

      if(denominator != 0.0)
         williams_buffer[i] = (highest_high - close[i]) * -100.0 / denominator;
      else
         williams_buffer[i] = -50.0; // Default value when range is zero
   }

   return true;
}

//+------------------------------------------------------------------+
//| TRIX - Triple Exponential Average                                 |
//+------------------------------------------------------------------+
bool CalculateTRIX(const double &prices[], int period, double &trix_buffer[])
{
   int size = ArraySize(prices);
   if(size < period || period <= 0)
      return false;

   ArrayResize(trix_buffer, size);
   ArrayInitialize(trix_buffer, 0.0);

   // Calculate three levels of EMA
   double ema1[], ema2[], ema3[];

   if(!CalculateEMA(prices, period, ema1))
      return false;

   if(!CalculateEMA(ema1, period, ema2))
      return false;

   if(!CalculateEMA(ema2, period, ema3))
      return false;

   // Calculate TRIX as rate of change of triple EMA
   for(int i = 1; i < size; i++)
   {
      if(ema3[i - 1] != 0.0)
         trix_buffer[i] = ((ema3[i] - ema3[i - 1]) / ema3[i - 1]) * 10000.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Momentum                                                           |
//+------------------------------------------------------------------+
bool CalculateMomentum(const double &prices[], int period, double &mom_buffer[])
{
   int size = ArraySize(prices);
   if(size <= period || period <= 0)
      return false;

   ArrayResize(mom_buffer, size);
   ArrayInitialize(mom_buffer, 0.0);

   // Momentum = Price - Price[period ago]
   for(int i = period; i < size; i++)
   {
      mom_buffer[i] = prices[i] - prices[i - period];
   }

   return true;
}

//+------------------------------------------------------------------+
//| ROC (Rate of Change)                                               |
//+------------------------------------------------------------------+
bool CalculateROC(const double &prices[], int period, double &roc_buffer[])
{
   int size = ArraySize(prices);
   if(size <= period || period <= 0)
      return false;

   ArrayResize(roc_buffer, size);
   ArrayInitialize(roc_buffer, 0.0);

   // ROC = ((Price - Price[period ago]) / Price[period ago]) * 100
   for(int i = period; i < size; i++)
   {
      if(prices[i - period] != 0.0)
         roc_buffer[i] = ((prices[i] - prices[i - period]) / prices[i - period]) * 100.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Aroon Oscillator                                                   |
//+------------------------------------------------------------------+
bool CalculateAroon(const double &high[], const double &low[],
                   int period, double &aroon_buffer[])
{
   int size = ArraySize(high);
   if(size < period || period <= 0)
      return false;

   ArrayResize(aroon_buffer, size);
   ArrayInitialize(aroon_buffer, 0.0);

   for(int i = period; i < size; i++)
   {
      // Find periods since highest high and lowest low
      int periods_since_high = 0;
      int periods_since_low = 0;

      double highest = high[i - period + 1];
      double lowest = low[i - period + 1];

      // Find highest high and its position
      for(int j = 0; j < period; j++)
      {
         int idx = i - period + 1 + j;
         if(high[idx] >= highest)
         {
            highest = high[idx];
            periods_since_high = period - 1 - j;
         }
      }

      // Find lowest low and its position
      for(int j = 0; j < period; j++)
      {
         int idx = i - period + 1 + j;
         if(low[idx] <= lowest)
         {
            lowest = low[idx];
            periods_since_low = period - 1 - j;
         }
      }

      // Calculate Aroon Up and Aroon Down
      double aroon_up = ((double)(period - periods_since_high) / period) * 100.0;
      double aroon_down = ((double)(period - periods_since_low) / period) * 100.0;

      // Aroon Oscillator = Aroon Up - Aroon Down
      aroon_buffer[i] = aroon_up - aroon_down;
   }

   return true;
}

//+------------------------------------------------------------------+
//| QQE (Quantitative Qualitative Estimation)                         |
//+------------------------------------------------------------------+
bool CalculateQQE(const double &prices[], int period, double &qqe_buffer[])
{
   int size = ArraySize(prices);
   if(size < period + 1 || period <= 0)
      return false;

   ArrayResize(qqe_buffer, size);
   ArrayInitialize(qqe_buffer, 0.0);

   // First calculate RSI
   double rsi[];
   if(!CalculateRSI(prices, period, rsi))
      return false;

   // Apply EMA smoothing to RSI
   if(!CalculateEMA(rsi, period, qqe_buffer))
      return false;

   return true;
}

//+------------------------------------------------------------------+
//| MACD Histogram (Impulse MACD)                                     |
//+------------------------------------------------------------------+
bool CalculateMACDHistogram(const double &prices[], int fast_period,
                           int slow_period, int signal_period,
                           double &macd_histogram[])
{
   int size = ArraySize(prices);
   if(size < slow_period || fast_period <= 0 || slow_period <= 0 || signal_period <= 0)
      return false;

   ArrayResize(macd_histogram, size);
   ArrayInitialize(macd_histogram, 0.0);

   // Calculate fast and slow EMAs
   double ema_fast[], ema_slow[];

   if(!CalculateEMA(prices, fast_period, ema_fast))
      return false;

   if(!CalculateEMA(prices, slow_period, ema_slow))
      return false;

   // Calculate MACD line
   double macd_line[];
   ArrayResize(macd_line, size);

   for(int i = 0; i < size; i++)
   {
      macd_line[i] = ema_fast[i] - ema_slow[i];
   }

   // Calculate signal line
   double signal_line[];
   if(!CalculateEMA(macd_line, signal_period, signal_line))
      return false;

   // Calculate histogram (MACD - Signal)
   for(int i = 0; i < size; i++)
   {
      macd_histogram[i] = macd_line[i] - signal_line[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| VOLUME INDICATORS                                                 |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| On Balance Volume (OBV)                                           |
//+------------------------------------------------------------------+
bool CalculateOBV(const double &close[], const long &volume[],
                  double &obv_buffer[])
{
   int size = ArraySize(close);
   if(size <= 0)
      return false;

   ArrayResize(obv_buffer, size);
   ArrayInitialize(obv_buffer, 0.0);

   // Initialize OBV with first bar's volume
   obv_buffer[0] = (double)volume[0];

   // Calculate cumulative OBV
   for(int i = 1; i < size; i++)
   {
      if(close[i] > close[i - 1])
         obv_buffer[i] = obv_buffer[i - 1] + (double)volume[i];
      else if(close[i] < close[i - 1])
         obv_buffer[i] = obv_buffer[i - 1] - (double)volume[i];
      else
         obv_buffer[i] = obv_buffer[i - 1];
   }

   return true;
}

//+------------------------------------------------------------------+
//| Money Flow Index (MFI)                                            |
//+------------------------------------------------------------------+
bool CalculateMFI(const double &high[], const double &low[],
                  const double &close[], const long &volume[],
                  int period, double &mfi_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(mfi_buffer, size);
   ArrayInitialize(mfi_buffer, 0.0);

   // Calculate typical price and money flow
   double typical_price[];
   double money_flow[];
   ArrayResize(typical_price, size);
   ArrayResize(money_flow, size);

   for(int i = 0; i < size; i++)
   {
      typical_price[i] = (high[i] + low[i] + close[i]) / 3.0;
      money_flow[i] = typical_price[i] * (double)volume[i];
   }

   // Calculate positive and negative money flow
   double positive_flow[];
   double negative_flow[];
   ArrayResize(positive_flow, size);
   ArrayResize(negative_flow, size);
   ArrayInitialize(positive_flow, 0.0);
   ArrayInitialize(negative_flow, 0.0);

   for(int i = 1; i < size; i++)
   {
      if(typical_price[i] > typical_price[i - 1])
         positive_flow[i] = money_flow[i];
      else if(typical_price[i] < typical_price[i - 1])
         negative_flow[i] = money_flow[i];
   }

   // Calculate rolling sums and MFI
   for(int i = period - 1; i < size; i++)
   {
      double positive_mf = 0.0;
      double negative_mf = 0.0;

      for(int j = 0; j < period; j++)
      {
         positive_mf += positive_flow[i - j];
         negative_mf += negative_flow[i - j];
      }

      double money_flow_ratio;
      if(negative_mf != 0.0)
         money_flow_ratio = positive_mf / negative_mf;
      else
         money_flow_ratio = 0.0;

      mfi_buffer[i] = 100.0 - (100.0 / (1.0 + money_flow_ratio));
   }

   return true;
}

//+------------------------------------------------------------------+
//| Chaikin Money Flow (CMF)                                          |
//+------------------------------------------------------------------+
bool CalculateCMF(const double &high[], const double &low[],
                  const double &close[], const long &volume[],
                  int period, double &cmf_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(cmf_buffer, size);
   ArrayInitialize(cmf_buffer, 0.0);

   // Calculate Money Flow Multiplier and Money Flow Volume
   double mf_multiplier[];
   double mf_volume[];
   ArrayResize(mf_multiplier, size);
   ArrayResize(mf_volume, size);

   for(int i = 0; i < size; i++)
   {
      double high_low = high[i] - low[i];
      if(high_low != 0.0)
         mf_multiplier[i] = ((close[i] - low[i]) - (high[i] - close[i])) / high_low;
      else
         mf_multiplier[i] = 0.0;

      mf_volume[i] = mf_multiplier[i] * (double)volume[i];
   }

   // Calculate CMF
   for(int i = period - 1; i < size; i++)
   {
      double mf_volume_sum = 0.0;
      double volume_sum = 0.0;

      for(int j = 0; j < period; j++)
      {
         mf_volume_sum += mf_volume[i - j];
         volume_sum += (double)volume[i - j];
      }

      if(volume_sum != 0.0)
         cmf_buffer[i] = (mf_volume_sum / volume_sum) * 100.0;
      else
         cmf_buffer[i] = 0.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Accumulation/Distribution Line (AD)                               |
//+------------------------------------------------------------------+
bool CalculateAD(const double &high[], const double &low[],
                 const double &close[], const long &volume[],
                 double &ad_buffer[])
{
   int size = ArraySize(close);
   if(size <= 0)
      return false;

   ArrayResize(ad_buffer, size);
   ArrayInitialize(ad_buffer, 0.0);

   // Calculate A/D line (cumulative)
   ad_buffer[0] = 0.0;

   for(int i = 1; i < size; i++)
   {
      double high_low = high[i] - low[i];
      double clv = 0.0;

      if(high_low != 0.0)
         clv = ((close[i] - low[i]) - (high[i] - close[i])) / high_low;

      ad_buffer[i] = ad_buffer[i - 1] + (clv * (double)volume[i]);
   }

   return true;
}

//+------------------------------------------------------------------+
//| Force Index                                                       |
//+------------------------------------------------------------------+
bool CalculateForceIndex(const double &close[], const long &volume[],
                         int period, double &force_buffer[])
{
   int size = ArraySize(close);
   if(size <= period || period <= 0)
      return false;

   ArrayResize(force_buffer, size);
   ArrayInitialize(force_buffer, 0.0);

   // Calculate Force Index: (Close - Close[period]) * Volume
   for(int i = period; i < size; i++)
   {
      double price_change = close[i] - close[i - period];
      force_buffer[i] = price_change * (double)volume[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| Waddah Attar Explosion (WAE)                                      |
//+------------------------------------------------------------------+
bool CalculateWAE(const double &high[], const double &low[],
                  const double &close[], int sensitivity, int fast, int slow,
                  int channel, double mult, double &wae_buffer[])
{
   int size = ArraySize(close);
   if(size < slow || size < channel)
      return false;

   ArrayResize(wae_buffer, size);
   ArrayInitialize(wae_buffer, 0.0);

   // Calculate fast and slow EMAs
   double ema_fast[], ema_slow[];
   if(!CalculateEMA(close, fast, ema_fast))
      return false;

   if(!CalculateEMA(close, slow, ema_slow))
      return false;

   // Calculate MACD
   double macd[];
   ArrayResize(macd, size);
   for(int i = 0; i < size; i++)
   {
      macd[i] = ema_fast[i] - ema_slow[i];
   }

   // Calculate standard deviation for dead zone
   double std[];
   ArrayResize(std, size);
   ArrayInitialize(std, 0.0);

   for(int i = channel - 1; i < size; i++)
   {
      std[i] = ArrayStdDev(close, i - channel + 1, channel);
   }

   // Calculate dead zone
   double dead_zone[];
   ArrayResize(dead_zone, size);
   for(int i = 0; i < size; i++)
   {
      dead_zone[i] = mult * std[i];
   }

   // Calculate trend (MACD change)
   double trend[];
   ArrayResize(trend, size);
   trend[0] = 0.0;

   for(int i = 1; i < size; i++)
   {
      trend[i] = macd[i] - macd[i - 1];
   }

   // Calculate WAE (explosion)
   for(int i = 1; i < size; i++)
   {
      double explosion_val = trend[i] * sensitivity;

      if(MathAbs(explosion_val) > dead_zone[i])
         wae_buffer[i] = explosion_val;
      else
         wae_buffer[i] = 0.0;
   }

   return true;
}

//+------------------------------------------------------------------+
//| OSCILLATORS & OTHER INDICATORS                                   |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| ADX (Average Directional Index) - Full Implementation             |
//+------------------------------------------------------------------+
bool CalculateADX(const double &high[], const double &low[],
                  const double &close[], int period, double &adx_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(adx_buffer, size);
   ArrayInitialize(adx_buffer, 0.0);

   // Calculate True Range
   double tr[];
   ArrayResize(tr, size);

   for(int i = 0; i < size; i++)
   {
      if(i == 0)
      {
         tr[i] = high[i] - low[i];
      }
      else
      {
         double tr1 = high[i] - low[i];
         double tr2 = MathAbs(high[i] - close[i-1]);
         double tr3 = MathAbs(low[i] - close[i-1]);
         tr[i] = MathMax(tr1, MathMax(tr2, tr3));
      }
   }

   // Calculate Plus DM and Minus DM
   double plus_dm[];
   double minus_dm[];
   ArrayResize(plus_dm, size);
   ArrayResize(minus_dm, size);
   ArrayInitialize(plus_dm, 0.0);
   ArrayInitialize(minus_dm, 0.0);

   for(int i = 1; i < size; i++)
   {
      double up_move = high[i] - high[i-1];
      double down_move = low[i-1] - low[i];

      if(up_move > down_move && up_move > 0)
      {
         plus_dm[i] = up_move;
         minus_dm[i] = 0.0;
      }
      else if(down_move > up_move && down_move > 0)
      {
         plus_dm[i] = 0.0;
         minus_dm[i] = down_move;
      }
      else
      {
         plus_dm[i] = 0.0;
         minus_dm[i] = 0.0;
      }
   }

   // Calculate ATR, Plus DI, Minus DI
   double atr[];
   double plus_di[];
   double minus_di[];
   ArrayResize(atr, size);
   ArrayResize(plus_di, size);
   ArrayResize(minus_di, size);
   ArrayInitialize(atr, 0.0);
   ArrayInitialize(plus_di, 0.0);
   ArrayInitialize(minus_di, 0.0);

   for(int i = period - 1; i < size; i++)
   {
      // Calculate smoothed TR (ATR)
      double tr_sum = 0.0;
      for(int j = 0; j < period; j++)
      {
         tr_sum += tr[i - j];
      }
      atr[i] = tr_sum / period;

      // Calculate smoothed Plus DM and Minus DM
      double plus_dm_sum = 0.0;
      double minus_dm_sum = 0.0;
      for(int j = 0; j < period; j++)
      {
         plus_dm_sum += plus_dm[i - j];
         minus_dm_sum += minus_dm[i - j];
      }

      // Calculate Plus DI and Minus DI
      if(atr[i] != 0.0)
      {
         plus_di[i] = 100.0 * plus_dm_sum / atr[i];
         minus_di[i] = 100.0 * minus_dm_sum / atr[i];
      }
      else
      {
         plus_di[i] = 0.0;
         minus_di[i] = 0.0;
      }
   }

   // Calculate DX and ADX
   double dx[];
   ArrayResize(dx, size);
   ArrayInitialize(dx, 0.0);

   for(int i = period - 1; i < size; i++)
   {
      double di_diff = MathAbs(plus_di[i] - minus_di[i]);
      double di_sum = plus_di[i] + minus_di[i];

      if(di_sum != 0.0)
      {
         dx[i] = 100.0 * di_diff / di_sum;
      }
      else
      {
         dx[i] = 0.0;
      }
   }

   // Smooth DX to get ADX
   for(int i = 2 * period - 2; i < size; i++)
   {
      double dx_sum = 0.0;
      for(int j = 0; j < period; j++)
      {
         dx_sum += dx[i - j];
      }
      adx_buffer[i] = dx_sum / period;
   }

   return true;
}

//+------------------------------------------------------------------+
//| DMI (Directional Movement Index) - Full Implementation            |
//+------------------------------------------------------------------+
bool CalculateDMI(const double &high[], const double &low[],
                  const double &close[], int period, double &dmi_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(dmi_buffer, size);
   ArrayInitialize(dmi_buffer, 0.0);

   // Calculate Plus DM and Minus DM
   double plus_dm[];
   double minus_dm[];
   ArrayResize(plus_dm, size);
   ArrayResize(minus_dm, size);
   ArrayInitialize(plus_dm, 0.0);
   ArrayInitialize(minus_dm, 0.0);

   for(int i = 1; i < size; i++)
   {
      double up_move = high[i] - high[i-1];
      double down_move = low[i-1] - low[i];

      if(up_move > down_move && up_move > 0)
      {
         plus_dm[i] = up_move;
         minus_dm[i] = 0.0;
      }
      else if(down_move > up_move && down_move > 0)
      {
         plus_dm[i] = 0.0;
         minus_dm[i] = down_move;
      }
      else
      {
         plus_dm[i] = 0.0;
         minus_dm[i] = 0.0;
      }
   }

   // Calculate smoothed Plus DM and Minus DM (Plus DI and Minus DI)
   double plus_di[];
   double minus_di[];
   ArrayResize(plus_di, size);
   ArrayResize(minus_di, size);
   ArrayInitialize(plus_di, 0.0);
   ArrayInitialize(minus_di, 0.0);

   for(int i = period - 1; i < size; i++)
   {
      double plus_dm_sum = 0.0;
      double minus_dm_sum = 0.0;
      for(int j = 0; j < period; j++)
      {
         plus_dm_sum += plus_dm[i - j];
         minus_dm_sum += minus_dm[i - j];
      }

      plus_di[i] = plus_dm_sum;
      minus_di[i] = minus_dm_sum;
   }

   // DMI = Plus DI - Minus DI
   for(int i = period - 1; i < size; i++)
   {
      dmi_buffer[i] = plus_di[i] - minus_di[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| Vortex Indicator - Full Implementation                             |
//+------------------------------------------------------------------+
bool CalculateVortex(const double &high[], const double &low[],
                     const double &close[], int period, double &vortex_buffer[])
{
   int size = ArraySize(close);
   if(size < period || period <= 0)
      return false;

   ArrayResize(vortex_buffer, size);
   ArrayInitialize(vortex_buffer, 0.0);

   // Calculate Vortex Movements and True Range
   double vm_plus[];
   double vm_minus[];
   double tr[];
   ArrayResize(vm_plus, size);
   ArrayResize(vm_minus, size);
   ArrayResize(tr, size);
   ArrayInitialize(vm_plus, 0.0);
   ArrayInitialize(vm_minus, 0.0);
   ArrayInitialize(tr, 0.0);

   for(int i = 1; i < size; i++)
   {
      vm_plus[i] = MathAbs(high[i] - low[i-1]);
      vm_minus[i] = MathAbs(low[i] - high[i-1]);

      double tr1 = high[i] - low[i];
      double tr2 = MathAbs(high[i] - close[i-1]);
      double tr3 = MathAbs(low[i] - close[i-1]);
      tr[i] = MathMax(tr1, MathMax(tr2, tr3));
   }

   // Calculate VI Plus and VI Minus
   double vi_plus[];
   double vi_minus[];
   ArrayResize(vi_plus, size);
   ArrayResize(vi_minus, size);
   ArrayInitialize(vi_plus, 0.0);
   ArrayInitialize(vi_minus, 0.0);

   for(int i = period; i < size; i++)
   {
      double vm_plus_sum = 0.0;
      double vm_minus_sum = 0.0;
      double tr_sum = 0.0;

      for(int j = 0; j < period; j++)
      {
         vm_plus_sum += vm_plus[i - j];
         vm_minus_sum += vm_minus[i - j];
         tr_sum += tr[i - j];
      }

      if(tr_sum != 0.0)
      {
         vi_plus[i] = vm_plus_sum / tr_sum;
         vi_minus[i] = vm_minus_sum / tr_sum;
      }
      else
      {
         vi_plus[i] = 0.0;
         vi_minus[i] = 0.0;
      }
   }

   // Vortex = VI Plus - VI Minus
   for(int i = period; i < size; i++)
   {
      vortex_buffer[i] = vi_plus[i] - vi_minus[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| COMPLEX OSCILLATORS                                               |
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| Impulse MACD (Alias for MACD Histogram)                           |
//+------------------------------------------------------------------+
bool CalculateImpulseMACD(const double &prices[], int fast_period,
                         int slow_period, int signal_period,
                         double &impulse_macd[])
{
   // Impulse MACD is the same as MACD Histogram
   return CalculateMACDHistogram(prices, fast_period, slow_period,
                                 signal_period, impulse_macd);
}

//+------------------------------------------------------------------+
//| Awesome Oscillator (AO)                                           |
//| Uses 5-period and 34-period SMAs of median price                  |
//+------------------------------------------------------------------+
bool CalculateAwesomeOscillator(const double &high[], const double &low[],
                               double &ao_buffer[])
{
   int size = ArraySize(high);
   if(size < 34)
      return false;

   ArrayResize(ao_buffer, size);
   ArrayInitialize(ao_buffer, 0.0);

   // Calculate median price
   double median[];
   ArrayResize(median, size);
   for(int i = 0; i < size; i++)
   {
      median[i] = (high[i] + low[i]) / 2.0;
   }

   // Calculate 5-period SMA
   double sma5[];
   if(!CalculateSMA(median, 5, sma5))
      return false;

   // Calculate 34-period SMA
   double sma34[];
   if(!CalculateSMA(median, 34, sma34))
      return false;

   // AO = SMA(5) - SMA(34)
   for(int i = 0; i < size; i++)
   {
      ao_buffer[i] = sma5[i] - sma34[i];
   }

   return true;
}

//+------------------------------------------------------------------+
//| Schaff Trend Cycle (STC)                                          |
//| Two-pass stochastic of MACD, smoothed with EMA                   |
//+------------------------------------------------------------------+
bool CalculateSchaffTrendCycle(const double &close[], int stc_period,
                              int fast_period, int slow_period,
                              double &stc_buffer[])
{
   int size = ArraySize(close);
   if(size < stc_period || size < fast_period || size < slow_period)
      return false;

   ArrayResize(stc_buffer, size);
   ArrayInitialize(stc_buffer, 0.0);

   // Step 1: Calculate MACD
   double ema_fast[], ema_slow[];
   if(!CalculateEMA(close, fast_period, ema_fast))
      return false;
   if(!CalculateEMA(close, slow_period, ema_slow))
      return false;

   double macd[];
   ArrayResize(macd, size);
   for(int i = 0; i < size; i++)
   {
      macd[i] = ema_fast[i] - ema_slow[i];
   }

   // Step 2: First pass stochastic of MACD
   double stoch1[];
   ArrayResize(stoch1, size);
   ArrayInitialize(stoch1, 0.0);

   for(int i = stc_period - 1; i < size; i++)
   {
      // Find min and max MACD over the period (shifted by 1)
      double min_macd = macd[i];
      double max_macd = macd[i];

      for(int j = 1; j < stc_period; j++)
      {
         if(i - j >= 0)
         {
            if(macd[i - j] < min_macd)
               min_macd = macd[i - j];
            if(macd[i - j] > max_macd)
               max_macd = macd[i - j];
         }
      }

      double denominator = max_macd - min_macd;
      if(denominator != 0.0)
      {
         stoch1[i] = ((macd[i] - min_macd) * 100.0) / denominator;
      }
      else
      {
         stoch1[i] = 0.0;
      }
   }

   // Step 3: Smooth first pass with EMA(3)
   double smooth1[];
   if(!CalculateEMA(stoch1, 3, smooth1))
      return false;

   // Step 4: Second pass stochastic
   double stoch2[];
   ArrayResize(stoch2, size);
   ArrayInitialize(stoch2, 0.0);

   for(int i = stc_period - 1; i < size; i++)
   {
      // Find min and max of smoothed first pass
      double min_smooth = smooth1[i];
      double max_smooth = smooth1[i];

      for(int j = 0; j < stc_period; j++)
      {
         if(i - j >= 0)
         {
            if(smooth1[i - j] < min_smooth)
               min_smooth = smooth1[i - j];
            if(smooth1[i - j] > max_smooth)
               max_smooth = smooth1[i - j];
         }
      }

      double denominator = max_smooth - min_smooth;
      if(denominator != 0.0)
      {
         stoch2[i] = ((smooth1[i] - min_smooth) * 100.0) / denominator;
      }
      else
      {
         stoch2[i] = 50.0;  // Default value when no range
      }
   }

   // Step 5: Final smoothing with EMA(3)
   double smooth2[];
   if(!CalculateEMA(stoch2, 3, smooth2))
      return false;

   // Convert to signal centered at 0 (subtract 50)
   for(int i = 0; i < size; i++)
   {
      stc_buffer[i] = smooth2[i] - 50.0;
   }

   return true;
}

#endif // INDICATORS_LIBRARY_MQH
//+------------------------------------------------------------------+
