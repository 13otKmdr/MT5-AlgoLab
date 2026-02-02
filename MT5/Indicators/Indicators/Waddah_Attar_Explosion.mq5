//+------------------------------------------------------------------+
//|                                       Waddah_Attar_Explosion.mq5 |
//|                                    NNFX Volume/Volatility Filter |
//|                                        Based on code by LazyBear |
//+------------------------------------------------------------------+
#property copyright "Gemini AI / NNFX Strategy Builder"
#property version   "1.03"
#property description "Waddah Attar Explosion - Optimized for NNFX Entry Blocking"
#property indicator_separate_window
#property indicator_buffers 5
#property indicator_plots   4

//--- Plot 1: Trend UP
#property indicator_label1  "Trend UP"
#property indicator_type1   DRAW_HISTOGRAM
#property indicator_color1  clrGreen
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Plot 2: Trend DOWN
#property indicator_label2  "Trend DOWN"
#property indicator_type2   DRAW_HISTOGRAM
#property indicator_color2  clrRed
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Plot 3: Explosion Line
#property indicator_label3  "Explosion Line"
#property indicator_type3   DRAW_LINE
#property indicator_color3  clrYellow
#property indicator_style3  STYLE_SOLID
#property indicator_width3  2

//--- Plot 4: Dead Zone Line (Fixed)
#property indicator_label4  "Dead Zone"
#property indicator_type4   DRAW_LINE
#property indicator_color4  clrDodgerBlue
#property indicator_style4  STYLE_SOLID
#property indicator_width4  2

//--- Inputs 
input int      InpSensitivity = 150; // Sensitivity
input int      InpFastLength  = 20;  // Fast MACD Length
input int      InpSlowLength  = 40;  // Slow MACD Length
input int      InpDeadZoneLen = 100; // Dead Zone ATR Period
input double   InpDeadZoneMult= 3.7; // Dead Zone Multiplier

//--- Buffers
double         TrendUpBuffer[];     // Buffer 0 -> Plot 1
double         TrendDnBuffer[];     // Buffer 1 -> Plot 2
double         ExplosionBuffer[];   // Buffer 2 -> Plot 3
double         DeadZoneBuffer[];    // Buffer 3 -> Plot 4
double         BlockBuffer[];       // Buffer 4 -> Calculations (Hidden)

//--- Handles
int            hMACD;
int            hATR;
int            hStdDev;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Mapping Buffers Sequentially
   SetIndexBuffer(0, TrendUpBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, TrendDnBuffer, INDICATOR_DATA);
   SetIndexBuffer(2, ExplosionBuffer, INDICATOR_DATA);
   SetIndexBuffer(3, DeadZoneBuffer, INDICATOR_DATA);
   SetIndexBuffer(4, BlockBuffer, INDICATOR_CALCULATIONS);

   //--- Plot properties
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);
   PlotIndexSetDouble(1, PLOT_EMPTY_VALUE, 0.0);
    PlotIndexSetDouble(2, PLOT_EMPTY_VALUE, 0.0);
    PlotIndexSetDouble(3, PLOT_EMPTY_VALUE, 0.0);

   //--- Indicator Handles
   hMACD = iMACD(_Symbol, _Period, InpFastLength, InpSlowLength, 9, PRICE_CLOSE);
   hATR  = iATR(_Symbol, _Period, InpDeadZoneLen);
   hStdDev = iStdDev(_Symbol, _Period, InpSlowLength, 0, MODE_SMA, PRICE_CLOSE);

   if(hMACD == INVALID_HANDLE || hATR == INVALID_HANDLE || hStdDev == INVALID_HANDLE)
   {
      Print("WAE: Failed to create indicator handles.");
      return(INIT_FAILED);
   }

   string short_name = StringFormat("WAE(%d,%d,%d)", InpSensitivity, InpFastLength, InpSlowLength);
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
   if(rates_total < InpSlowLength) return(0);

   //--- Set Series
   ArraySetAsSeries(TrendUpBuffer, true);
   ArraySetAsSeries(TrendDnBuffer, true);
   ArraySetAsSeries(ExplosionBuffer, true);
   ArraySetAsSeries(DeadZoneBuffer, true);
   ArraySetAsSeries(BlockBuffer, true);

   //--- Temporary Arrays
   double macd[];
   double atr[];
   double stddev[];
   ArraySetAsSeries(macd, true);
   ArraySetAsSeries(atr, true);
   ArraySetAsSeries(stddev, true);

   //--- Determine Range
   int to_copy;
   if(prev_calculated > rates_total || prev_calculated <= 0) 
      to_copy = rates_total;
   else
   {
      to_copy = rates_total - prev_calculated;
      to_copy++;
   }

   // Ensure we copy enough for the lookback (i+1)
   int macd_needed = to_copy + 1;
   if(macd_needed > rates_total) macd_needed = rates_total;

   //--- Copy Data
   if(CopyBuffer(hMACD, 0, 0, macd_needed, macd) < macd_needed) return(0);
   if(CopyBuffer(hATR, 0, 0, to_copy, atr) < to_copy) return(0);
   if(CopyBuffer(hStdDev, 0, 0, to_copy, stddev) < to_copy) return(0);

   //--- Main Loop
   for(int i = 0; i < to_copy; i++)
   {
      // Safety check for history
      if(i >= macd_needed - 1) 
      {
          TrendUpBuffer[i] = 0;
          TrendDnBuffer[i] = 0;
          ExplosionBuffer[i] = 0;
          DeadZoneBuffer[i] = 0;
          BlockBuffer[i] = 0;
          continue;
      }

      // 1. Calculate Trend Power
      double macd_curr = macd[i];
      double macd_prev = macd[i+1];
      double trend = (macd_curr - macd_prev) * InpSensitivity;

      // 2. Separate into Up/Down
      if(trend >= 0)
      {
         TrendUpBuffer[i] = trend;
         TrendDnBuffer[i] = 0;
      }
      else
      {
         TrendUpBuffer[i] = 0;
         TrendDnBuffer[i] = -trend; 
      }

      // 3. Calculate Explosion using Standard Deviation (non-Bollinger)
      double explosion = stddev[i];
      ExplosionBuffer[i] = explosion;

      // 4. Calculate Dead Zone
      double deadZone = atr[i] * InpDeadZoneMult;
      DeadZoneBuffer[i] = deadZone;

      // 5. Block Signal: explosion below dead zone
      BlockBuffer[i] = (explosion < deadZone) ? 1.0 : 0.0;
   }

   return(rates_total);
}
