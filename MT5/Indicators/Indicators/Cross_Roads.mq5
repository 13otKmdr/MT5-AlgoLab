//+------------------------------------------------------------------+
//|                                                   Crossroads.mq5 |
//|                        NNFX Strategist | Reconstructed Logic     |
//|                                      https://stonehillforex.com/ |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategist"
#property link      "https://stonehillforex.com/"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 2
#property indicator_plots   2

//--- Plot Green (Bullish)
#property indicator_label1  "Crossroads Green"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrLime
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Plot Magenta (Bearish)
#property indicator_label2  "Crossroads Magenta"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrMagenta
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Inputs
input int      StartLen         = 2;    // StartLen (Offset/Shift)
input int      LOOKBACK_period  = 24;   // Lookback Period

//--- Buffers
double         GreenBuffer[];
double         MagentaBuffer[];

//+------------------------------------------------------------------+
//| Custom Indicator Initialization Function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   // Validate Inputs
   if(StartLen < 0) {
      Print("Error: StartLen must be >= 0");
      return(INIT_PARAMETERS_INCORRECT);
   }
   if(StartLen >= LOOKBACK_period) {
      Print("Error: StartLen must be < LOOKBACK_period");
      return(INIT_PARAMETERS_INCORRECT);
   }

   // Mapping buffers
   SetIndexBuffer(0, GreenBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, MagentaBuffer, INDICATOR_DATA);

   // Plot names
   PlotIndexSetString(0, PLOT_LABEL, "Crossroads Green (High/Std)");
   PlotIndexSetString(1, PLOT_LABEL, "Crossroads Magenta (Low/Inv)");

   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Custom Indicator Iteration Function                              |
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
   // Check for sufficient data
   if(rates_total < LOOKBACK_period + StartLen + 1)
      return 0;

   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   // Main Calculation Loop
   for(int i = start; i < rates_total; i++)
     {
      // Calculate index offset for "StartLen" logic
      // The snippet says "math begins to gather data" at StartLen.
      // We process the candle at 'i', but the data window starts at i + StartLen?
      // Or we simply look back from i, but skip the first 'StartLen' candles?
      // "Does not take into account the latest specified number of period candles" implies a shift.
      
      // We will treat StartLen as a shift into the past for the data window.
      // Green Line: Standard WMA of Highs (Recent data heavy)
      GreenBuffer[i] = CalculateWMA(high, i, LOOKBACK_period, StartLen);
      
      // Magenta Line: Inverse WMA of Lows (Past data heavy)
      // Note: If they don't cross often, swap Logic in testing. 
      // Based on "Crossroads" name, they must intersect.
      MagentaBuffer[i] = CalculateInverseWMA(low, i, LOOKBACK_period, StartLen);
     }

   return(rates_total);
  }

inline double CalculateWMA(const double &price[], int index, int period, int shift)
{
   double numerator = 0.0;
   double denominator = 0.0;
   
   // Check bounds
   if (index - shift - period + 1 < 0) return 0.0; // Not enough data in history? 
   // Actually OnCalculate loops forward (i=0 is oldest in MT4, but MT5 array is usually indexed 0=oldest or 0=newest?)
   // Default MT5 OnCalculate arrays are not set as series. Index 0 is OLDEST.
   // So we look back from index.
   
   if (index < period + shift - 1) return 0.0;

   for (int k = 0; k < period; k++)
   {
      // Access data at: index - shift - k
      // Standard WMA: Weight increases as data gets closer to (index - shift)
      // Weight k=0 (Most recent) = period
      // Weight k=period-1 (Oldest) = 1
      // Wait, standard WMA formula: sum(Price[i] * i) / sum(i)
      // Usually P0 * N + P1 * (N-1) ... 
      
      int dataIdx = index - shift - k;
      double weight = period - k; // Recent data (k=0) gets highest weight 'period'
      
      numerator += price[dataIdx] * weight;
      denominator += weight;
   }
   
   return (denominator != 0) ? numerator / denominator : 0.0;
}

inline double CalculateInverseWMA(const double &price[], int index, int period, int shift)
{
   double numerator = 0.0;
   double denominator = 0.0;
   
   if (index < period + shift - 1) return 0.0;

   for (int k = 0; k < period; k++)
   {
      // Access data at: index - shift - k
      int dataIdx = index - shift - k;
      
      // Inverse WMA: Recent data (k=0) gets lowest weight '1'
      // Oldest data (k=period-1) gets highest weight 'period'
      double weight = k + 1; 
      
      numerator += price[dataIdx] * weight;
      denominator += weight;
   }
   
   return (denominator != 0) ? numerator / denominator : 0.0;
}
//+------------------------------------------------------------------+
