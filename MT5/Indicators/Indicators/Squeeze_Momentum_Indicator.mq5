//+------------------------------------------------------------------+
//|                                              SqueezeMomentum.mq5 |
//|                                  Based on LazyBear's Pine Script |
//|                                      Converted for MetaTrader 5  |
//+------------------------------------------------------------------+
#property copyright "LazyBear / Converted"
#property link      "https://www.tradingview.com/v/4IneGo8h/"
#property version   "1.00"
#property indicator_separate_window
#property indicator_buffers 5
#property indicator_plots   2

//--- Plot settings
#property indicator_label1  "Momentum"
#property indicator_type1   DRAW_COLOR_HISTOGRAM
#property indicator_color1  clrLime, clrGreen, clrRed, clrMaroon
#property indicator_style1  STYLE_SOLID
#property indicator_width1  4

#property indicator_label2  "Squeeze Status"
#property indicator_type2   DRAW_COLOR_ARROW
#property indicator_color2  clrBlack, clrBlue, clrGray
#property indicator_width2  2

//--- Inputs
input group             "Parameters"
input int               bb_squeeze_length = 20;       // BB Length
input double            bb_squeeze_mult = 2.0;      // BB Multiplier
input int               bb_squeeze_lengthKC = 20;    // KC Length
input double            bb_squeeze_multKC = 1.5;      // KC Multiplier
input bool              bb_squeeze_useTrueRange = true;     // Use True Range for KC?

//--- Buffers
double BufferMono[];        // Histogram Values
double BufferMonoColor[];   // Histogram Colors
double BufferSqueeze[];     // Squeeze Dots (0 line)
double BufferSqueezeColor[];// Squeeze Colors
double BufferCalc[];        // Internal calculation buffer

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Mapping buffers
   SetIndexBuffer(0, BufferMono, INDICATOR_DATA);
   SetIndexBuffer(1, BufferMonoColor, INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2, BufferSqueeze, INDICATOR_DATA);
   SetIndexBuffer(3, BufferSqueezeColor, INDICATOR_COLOR_INDEX);
   SetIndexBuffer(4, BufferCalc, INDICATOR_CALCULATIONS);

   //--- Plot settings
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);
   PlotIndexSetInteger(1, PLOT_ARROW, 159); // 159 is a large dot (Wingdings)

   //--- Naming
   string short_name = StringFormat("SQZMOM_LB(%d, %.1f, %d, %.1f)", bb_squeeze_length, bb_squeeze_mult, bb_squeeze_lengthKC, bb_squeeze_multKC);
   IndicatorSetString(INDICATOR_SHORTNAME, short_name);
   
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Custom indicator iteration function                              |
//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int &spread[])
{
   int required_bars = MathMax(bb_squeeze_length, bb_squeeze_lengthKC);
   if(rates_total < required_bars) return(0);

   int limit = rates_total - prev_calculated;
   if(limit > 1) limit = rates_total - required_bars -1;
   
   //--- Main Calculation Loop
   for(int i = limit; i < rates_total; i++)
   {
      // 1. Calculate Bollinger Bands components
      double sma_bb = SimpleMA(i, bb_squeeze_length, close);
      double st_dev = StdDev(i, bb_squeeze_length, close, sma_bb);
      
      double upperBB = sma_bb + (st_dev * bb_squeeze_mult);
      double lowerBB = sma_bb - (st_dev * bb_squeeze_mult);

      // 2. Calculate Keltner Channel components
      double sma_kc = SimpleMA(i, bb_squeeze_lengthKC, close);
      double range_ma = 0.0;
      
      // Calculate TR SMA manually
      double sum_tr = 0.0;
      for(int k=0; k<bb_squeeze_lengthKC; k++)
      {
         int idx = i - k;
         if (bb_squeeze_useTrueRange)
            sum_tr += MathMax(high[idx], close[idx-1]) - MathMin(low[idx], close[idx-1]);
         else
            sum_tr += (high[idx] - low[idx]);
      }
      range_ma = sum_tr / bb_squeeze_lengthKC;

      double upperKC = sma_kc + (range_ma * bb_squeeze_multKC);
      double lowerKC = sma_kc - (range_ma * bb_squeeze_multKC);

      // 3. Determine Squeeze State
      bool sqzOn = (lowerBB > lowerKC) && (upperBB < upperKC);
      bool sqzOff = (lowerBB < lowerKC) && (upperBB > upperKC);
      bool noSqz = (!sqzOn && !sqzOff);

      // Set Squeeze Dot Color
      BufferSqueeze[i] = 0; // Always plot on zero line
      if(noSqz) BufferSqueezeColor[i] = 1;      // Blue (No Squeeze)
      else if(sqzOn) BufferSqueezeColor[i] = 0; // Black (Squeeze ON)
      else BufferSqueezeColor[i] = 2;           // Gray (Squeeze Release/Off)

      // 4. Calculate Momentum Value (Linear Regression source)
      double highest = high[i];
      double lowest = low[i];
      
      // Get highest/lowest over KC period
      for(int k=1; k<bb_squeeze_lengthKC; k++) {
         if(high[i-k] > highest) highest = high[i-k];
         if(low[i-k] < lowest) lowest = low[i-k];
      }
      
      double avg_hl = (highest + lowest) / 2.0;
      double sma_mom = SimpleMA(i, bb_squeeze_lengthKC, close);
      double avg_val = (avg_hl + sma_mom) / 2.0;
      
      BufferCalc[i] = close[i] - avg_val;

      // 5. Linear Regression on BufferCalc over KC length
      BufferMono[i] = LinearRegression(i, bb_squeeze_lengthKC, BufferCalc);

      // 6. Histogram Color Logic
      double val = BufferMono[i];
      double val_prev = (i > 0) ? BufferMono[i-1] : 0;

      if(val > 0) {
         if(val > val_prev) BufferMonoColor[i] = 0; // Lime
         else BufferMonoColor[i] = 1;               // Green
      } else {
         if(val < val_prev) BufferMonoColor[i] = 2; // Red
         else BufferMonoColor[i] = 3;               // Maroon
      }
   }

   return(rates_total);
}

//+------------------------------------------------------------------+
//| Helper: Simple Moving Average                                    |
//+------------------------------------------------------------------+
double SimpleMA(const int index, const int period, const double &price[])
{
   double sum=0.0;
   for(int i=0; i<period; i++) sum += price[index-i];
   return(sum/period);
}

//+------------------------------------------------------------------+
//| Helper: Standard Deviation                                       |
//+------------------------------------------------------------------+
double StdDev(const int index, const int period, const double &price[], double ma)
{
   double sum=0.0;
   for(int i=0; i<period; i++) sum += MathPow(price[index-i] - ma, 2);
   return(MathSqrt(sum/period));
}

//+------------------------------------------------------------------+
//| Helper: Linear Regression (End Value)                            |
//+------------------------------------------------------------------+
double LinearRegression(const int index, const int period, const double &src[])
{
   double sum_x = 0, sum_y = 0, sum_xy = 0, sum_xx = 0;
   
   // x is 0 to period-1
   for(int k=0; k<period; k++)
   {
      double y = src[index - (period - 1) + k]; // Get values chronologically
      double x = k;
      
      sum_x += x;
      sum_y += y;
      sum_xy += (x*y);
      sum_xx += (x*x);
   }
   
   double m = (period * sum_xy - sum_x * sum_y) / (period * sum_xx - sum_x * sum_x);
   double b = (sum_y - m * sum_x) / period;
   
   // Return the projected value at the current bar (x = period - 1)
   return (m * (period - 1) + b);
}
//+------------------------------------------------------------------+
