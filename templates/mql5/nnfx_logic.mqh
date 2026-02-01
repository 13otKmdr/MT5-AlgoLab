//+------------------------------------------------------------------+
//|                                                  nnfx_logic.mqh |
//|                                   MT5-AlgoLab NNFX Logic Library |
//|              NNFX Strategy Entry/Exit Logic for MT5 Expert Advisors |
//+------------------------------------------------------------------+
#property copyright "MT5-AlgoLab"
#property version   "1.00"
#property strict

#ifndef NNFX_LOGIC_MQH
#define NNFX_LOGIC_MQH

//+------------------------------------------------------------------+
//| Signal Type Enumeration                                           |
//+------------------------------------------------------------------+
enum ENUM_SIGNAL_TYPE
{
   SIGNAL_CROSS_ZERO,      // Signal crosses zero line
   SIGNAL_CROSS_LEVEL,     // Signal crosses threshold level
   SIGNAL_DIRECTION,       // Signal direction (rising/falling)
   SIGNAL_THRESHOLD        // Signal above/below threshold
};

//+------------------------------------------------------------------+
//| NNFX Signal Configuration Structure                              |
//+------------------------------------------------------------------+
struct SNNFXSignalConfig
{
   ENUM_SIGNAL_TYPE signal_type;
   double threshold;
};

//+------------------------------------------------------------------+
//| Normalize indicator signal to 1 (bull), -1 (bear), 0 (neutral)  |
//+------------------------------------------------------------------+
// Converts raw indicator values to standardized NNFX signals
// Based on signal type and threshold configuration
//
// Parameters:
//   data[] - Raw indicator values (series indexed)
//   config - Signal configuration (type and threshold)
//   index  - Bar index to check (0 = current, 1 = previous)
//   result - Output signal value (1, -1, or 0)
//
// Returns: true on success, false on error
//+------------------------------------------------------------------+
bool NormalizeSignal(const double &data[], const SNNFXSignalConfig &config,
                     int index, int &result)
{
   // Validate index
   int size = ArraySize(data);
   if(index < 0 || index >= size)
   {
      result = 0;
      return false;
   }

   double value = data[index];
   double threshold = config.threshold;

   // Initialize result
   result = 0;

   switch(config.signal_type)
   {
      case SIGNAL_CROSS_ZERO:
         // Signal above threshold = bull (1), below = bear (-1)
         if(value > threshold)
            result = 1;
         else if(value < -threshold)
            result = -1;
         break;

      case SIGNAL_CROSS_LEVEL:
         // Single threshold: above = bull, below = bear
         if(value > threshold)
            result = 1;
         else if(value < threshold)
            result = -1;
         break;

      case SIGNAL_DIRECTION:
         // Check if indicator is rising or falling
         if(index + 1 >= size)
         {
            result = 0;
            return true;
         }

         double diff = value - data[index + 1];
         if(diff > threshold)
            result = 1;
         else if(diff < -threshold)
            result = -1;
         break;

      case SIGNAL_THRESHOLD:
         // For volume indicators: above threshold = active (1), below = inactive (0)
         if(value > threshold)
            result = 1;
         else
            result = 0;
         break;

      default:
         result = 0;
         return false;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Check for NNFX Entry Signal                                      |
//+------------------------------------------------------------------+
// Implements NNFX entry rules with one-candle rule and bridge-too-far
//
// NNFX Entry Conditions:
// 1. C1 (Trigger) generates new signal (flip from previous bar)
// 2. One-Candle Rule: Can enter on trigger bar OR next bar if delayed
// 3. C2 (Confirmation) aligns with C1 direction
// 4. Baseline Filter: Price on correct side of baseline
// 5. Volume Filter: Volume indicator is active (if used)
//
// Parameters:
//   c1_signals[]     - C1 (trigger) normalized signals
//   c2_signals[]     - C2 (confirmation) normalized signals
//   baseline[]       - Baseline values (MA, etc.)
//   vol_signals[]    - Volume indicator normalized signals
//   close[]          - Close prices
//   index            - Current bar index
//   signal_direction - Output: 1 for long, -1 for short, 0 for none
//
// Returns: true if entry signal detected, false otherwise
//+------------------------------------------------------------------+
bool CheckEntrySignal(const double &c1_signals[], const double &c2_signals[],
                      const double &baseline[], const double &vol_signals[],
                      const double &close[], int index, int &signal_direction)
{
   signal_direction = 0;

   // Validate we have enough bars for lookback
   int size = ArraySize(c1_signals);
   if(index + 2 >= size)
      return false;

   // Get C1 (trigger) signal at current and previous bars
   int c1_now = (int)c1_signals[index];
   int c1_prev = (int)c1_signals[index + 1];
   int c1_prev2 = (int)c1_signals[index + 2];

   // Detect C1 direction and check for new signal
   int c1_direction = 0;
   bool is_delayed = false;

   // Check for NEW signal (flip from previous bar)
   if(c1_now == 1 && c1_prev != 1)
   {
      c1_direction = 1;  // New long signal
   }
   else if(c1_now == -1 && c1_prev != -1)
   {
      c1_direction = -1; // New short signal
   }
   // One-Candle Rule: Check if we're on the bar after the flip
   else if(c1_now == 1 && c1_prev == 1 && c1_prev2 != 1)
   {
      c1_direction = 1;
      is_delayed = true;
   }
   else if(c1_now == -1 && c1_prev == -1 && c1_prev2 != -1)
   {
      c1_direction = -1;
      is_delayed = true;
   }

   // No C1 signal detected
   if(c1_direction == 0)
      return false;

   // Check C2 (Confirmation) alignment
   int c2_now = (int)c2_signals[index];
   if(c2_now != c1_direction)
   {
      // C2 doesn't align with C1 direction
      return false;
   }

   // Check Baseline Filter
   double current_price = close[index];
   double baseline_value = baseline[index];

   if(c1_direction == 1)
   {
      // Long: Price must be above baseline
      if(current_price <= baseline_value)
         return false;
   }
   else if(c1_direction == -1)
   {
      // Short: Price must be below baseline
      if(current_price >= baseline_value)
         return false;
   }

   // Check Volume Filter (if volume signals provided)
   if(ArraySize(vol_signals) > index)
   {
      int vol_now = (int)vol_signals[index];

      // Volume must be active (1) for entry
      // Volume indicator typically returns 1 when volatility/volume is sufficient
      if(vol_now != 1)
         return false;
   }

   // All conditions met - valid entry signal
   signal_direction = c1_direction;
   return true;
}

//+------------------------------------------------------------------+
//| Exit Reason Enumeration                                          |
//+------------------------------------------------------------------+
enum ENUM_EXIT_REASON
{
   EXIT_NONE,              // No exit signal
   EXIT_STOP_LOSS,         // Stop loss hit
   EXIT_TAKE_PROFIT,       // Take profit hit
   EXIT_MAX_HOLD,          // Maximum hold time reached
   EXIT_INDICATOR          // Exit indicator flipped
};

//+------------------------------------------------------------------+
//| Check for NNFX Exit Signal (Comprehensive)                        |
//+------------------------------------------------------------------+
// Implements full NNFX exit logic with multiple exit conditions
//
// Exit Conditions (checked in order):
// 1. Max Hold Time - Position held too long (configurable bars)
// 2. Stop Loss Hit - Price crossed stop loss level
// 3. Take Profit Hit - Price crossed take profit level
// 4. Exit Indicator Flip - Exit indicator flipped against position
//
// Parameters:
//   high[]            - High prices
//   low[]             - Low prices
//   close[]           - Close prices
//   exit_signals[]    - Exit indicator normalized signals
//   index             - Current bar index
//   entry_bar         - Bar index where position was entered
//   stop_loss         - Stop loss price level
//   take_profit       - Take profit price level (0 if not used)
//   max_hold_bars     - Maximum bars to hold position (0 = no limit)
//   position_direction - Position direction (1 = long, -1 = short)
//   exit_reason       - Output: Reason for exit signal
//   exit_price        - Output: Price at which to exit
//
// Returns: true if exit signal detected, false otherwise
//+------------------------------------------------------------------+
bool CheckExitSignal(const double &high[], const double &low[], const double &close[],
                     const double &exit_signals[], int index, int entry_bar,
                     double stop_loss, double take_profit, int max_hold_bars,
                     int position_direction, ENUM_EXIT_REASON &exit_reason, double &exit_price)
{
   // Initialize outputs
   exit_reason = EXIT_NONE;
   exit_price = 0.0;

   // Validate inputs
   if(position_direction == 0)
      return false;

   int size = ArraySize(close);
   if(index >= size || index < 0)
      return false;

   // Get current bar prices
   double bar_high = high[index];
   double bar_low = low[index];
   double bar_close = close[index];

   // 1. Check Max Hold Time
   if(max_hold_bars > 0)
   {
      int bars_held = entry_bar - index;  // Series indexing: entry_bar < index
      if(bars_held >= max_hold_bars)
      {
         exit_reason = EXIT_MAX_HOLD;
         exit_price = bar_close;
         return true;
      }
   }

   // 2. Check Stop Loss
   if(stop_loss > 0.0)
   {
      if(position_direction == 1)  // Long position
      {
         // Stop loss hit if low crosses below SL
         if(bar_low <= stop_loss)
         {
            exit_reason = EXIT_STOP_LOSS;
            exit_price = stop_loss;  // Exit at SL level
            return true;
         }
      }
      else if(position_direction == -1)  // Short position
      {
         // Stop loss hit if high crosses above SL
         if(bar_high >= stop_loss)
         {
            exit_reason = EXIT_STOP_LOSS;
            exit_price = stop_loss;  // Exit at SL level
            return true;
         }
      }
   }

   // 3. Check Take Profit
   if(take_profit > 0.0)
   {
      if(position_direction == 1)  // Long position
      {
         // Take profit hit if high crosses above TP
         if(bar_high >= take_profit)
         {
            exit_reason = EXIT_TAKE_PROFIT;
            exit_price = take_profit;  // Exit at TP level
            return true;
         }
      }
      else if(position_direction == -1)  // Short position
      {
         // Take profit hit if low crosses below TP
         if(bar_low <= take_profit)
         {
            exit_reason = EXIT_TAKE_PROFIT;
            exit_price = take_profit;  // Exit at TP level
            return true;
         }
      }
   }

   // 4. Check Exit Indicator Flip
   if(ArraySize(exit_signals) > index)
   {
      int exit_now = (int)exit_signals[index];

      // Exit indicator flipped against position
      if(position_direction == 1 && exit_now == -1)  // Long + bearish exit signal
      {
         exit_reason = EXIT_INDICATOR;
         exit_price = bar_close;
         return true;
      }
      else if(position_direction == -1 && exit_now == 1)  // Short + bullish exit signal
      {
         exit_reason = EXIT_INDICATOR;
         exit_price = bar_close;
         return true;
      }
   }

   // No exit signal detected
   return false;
}

//+------------------------------------------------------------------+
//| Helper: Convert indicator buffer to signals                      |
//+------------------------------------------------------------------+
// Converts raw indicator buffer to normalized signals array
// Useful for processing indicator handles in EA
//
// Parameters:
//   raw_buffer[] - Raw indicator values
//   config       - Signal configuration
//   signals[]    - Output normalized signals array
//   count        - Number of bars to process
//
// Returns: true on success, false on error
//+------------------------------------------------------------------+
bool BufferToSignals(const double &raw_buffer[], const SNNFXSignalConfig &config,
                     double &signals[], int count)
{
   if(ArraySize(raw_buffer) < count)
      return false;

   ArrayResize(signals, count);
   ArraySetAsSeries(signals, true);

   int result;
   for(int i = 0; i < count; i++)
   {
      if(!NormalizeSignal(raw_buffer, config, i, result))
      {
         signals[i] = 0;
         continue;
      }
      signals[i] = (double)result;
   }

   return true;
}

//+------------------------------------------------------------------+
//| Helper: Detect signal flip (cross)                               |
//+------------------------------------------------------------------+
// Detects when a signal changes from one state to another
// Used for precise entry/exit timing
//
// Parameters:
//   signals[] - Normalized signals array
//   index     - Current bar index
//   from      - Previous state (-1, 0, or 1)
//   to        - New state (-1, 0, or 1)
//
// Returns: true if flip detected, false otherwise
//+------------------------------------------------------------------+
bool DetectSignalFlip(const double &signals[], int index, int from, int to)
{
   int size = ArraySize(signals);
   if(index + 1 >= size)
      return false;

   int now = (int)signals[index];
   int prev = (int)signals[index + 1];

   if(now == to && prev == from)
      return true;

   return false;
}

//+------------------------------------------------------------------+
//| Helper: Check baseline filter                                    |
//+------------------------------------------------------------------+
// Validates price position relative to baseline
// Core NNFX trend filter
//
// Parameters:
//   price     - Current price to check
//   baseline  - Baseline value (MA, etc.)
//   direction - Desired direction (1 = long, -1 = short)
//
// Returns: true if price passes filter, false otherwise
//+------------------------------------------------------------------+
bool CheckBaselineFilter(double price, double baseline, int direction)
{
   if(direction == 1)
      return (price > baseline);  // Long: price above baseline
   else if(direction == -1)
      return (price < baseline);  // Short: price below baseline

   return false;
}

//+------------------------------------------------------------------+
//| Helper: Get exit reason as string                                |
//+------------------------------------------------------------------+
// Converts exit reason enum to human-readable string
// Useful for logging and debugging
//
// Parameters:
//   reason - Exit reason enum value
//
// Returns: String representation of exit reason
//+------------------------------------------------------------------+
string GetExitReasonString(ENUM_EXIT_REASON reason)
{
   switch(reason)
   {
      case EXIT_STOP_LOSS:   return "Stop Loss";
      case EXIT_TAKE_PROFIT: return "Take Profit";
      case EXIT_MAX_HOLD:    return "Max Hold Time";
      case EXIT_INDICATOR:   return "Exit Indicator";
      case EXIT_NONE:        return "None";
      default:               return "Unknown";
   }
}

#endif // NNFX_LOGIC_MQH
//+------------------------------------------------------------------+
