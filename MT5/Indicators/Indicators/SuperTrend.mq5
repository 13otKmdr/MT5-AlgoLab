//+------------------------------------------------------------------+
//|                                                   SuperTrend.mq5 |
//|                                    NNFX C2 - SuperTrend Filter   |
//+------------------------------------------------------------------+
#property copyright "NNFX/Gemini"
#property link      ""
#property version   "1.10"
#property indicator_chart_window
#property indicator_buffers 5
#property indicator_plots   1

//--- Plot definitions
#property indicator_label1  "SuperTrend"
#property indicator_type1   DRAW_COLOR_LINE
#property indicator_color1  clrLimeGreen, clrRed
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Inputs (to match Settings.mqh)
input double ST_mult   = 1.5;   // SuperTrend Multiplier
input int    ST_length = 15;    // SuperTrend Period
// src_ST is not used in the original Pine logic, which uses hl2 for the base.
// We will follow the Pine logic. The EA does not pass this parameter anyway.

//--- Buffers
double STLineBuffer[];     // Main plot buffer
double ColorBuffer[];      // Color for the main plot
double TrendBuffer[];      // Internal: 1 for up, -1 for down
double UpLevelBuffer[];    // Internal: Upper band calculation
double DownLevelBuffer[];  // Internal: Lower band calculation

//--- Handles
int    AtrHandle;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Set buffer mappings
   SetIndexBuffer(0, STLineBuffer,    INDICATOR_DATA);
   SetIndexBuffer(1, ColorBuffer,     INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2, TrendBuffer,     INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, UpLevelBuffer,   INDICATOR_CALCULATIONS);
   SetIndexBuffer(4, DownLevelBuffer, INDICATOR_CALCULATIONS);
   
   //--- Set plot properties
   PlotIndexSetString(0, PLOT_LABEL, "SuperTrend");
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);

   //--- Get handle for iATR
   AtrHandle = iATR(_Symbol, _Period, ST_length);
   if(AtrHandle == INVALID_HANDLE)
   {
      Print("Error creating ATR handle - Error ", GetLastError());
      return(INIT_FAILED);
   }
   
   IndicatorSetString(INDICATOR_SHORTNAME, StringFormat("SuperTrend(%d, %.1f)", ST_length, ST_mult));
   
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
   if(rates_total < ST_length) return(0);

   //--- Get ATR values
   double atr_values[];
   int copied = CopyBuffer(AtrHandle, 0, 0, rates_total, atr_values);
   if(copied < rates_total) return 0;

   //--- Determine calculation range
   int start;
   if(prev_calculated == 0)
   {
      start = 1;
      TrendBuffer[0] = 1; // Start with an uptrend
      UpLevelBuffer[0] = 0;
      DownLevelBuffer[0] = 0;
      STLineBuffer[0] = 0;
   }
   else
   {
      start = prev_calculated - 1;
   }

   //--- Main loop
   for(int i = start; i < rates_total; i++)
   {
      double hl2 = (high[i] + low[i]) / 2.0;
      double atr = atr_values[i];

      //--- Calculate current up and down levels
      double up_level = hl2 - (ST_mult * atr);
      double down_level = hl2 + (ST_mult * atr);
      
      //--- Smooth the levels based on previous trend direction
      double prev_up_level = UpLevelBuffer[i-1];
      double prev_down_level = DownLevelBuffer[i-1];

      UpLevelBuffer[i]   = (close[i-1] > prev_up_level)   ? MathMax(up_level, prev_up_level)   : up_level;
      DownLevelBuffer[i] = (close[i-1] < prev_down_level) ? MathMin(down_level, prev_down_level) : down_level;

      //--- Determine trend direction
      double prev_trend = TrendBuffer[i-1];
      double current_trend = prev_trend;
      
      if(close[i] > prev_down_level)
         current_trend = 1;
      else if(close[i] < prev_up_level)
         current_trend = -1;
         
      TrendBuffer[i] = current_trend;

      //--- Set the final SuperTrend line value and color
      if(current_trend == 1)
      {
         STLineBuffer[i] = UpLevelBuffer[i];
         ColorBuffer[i] = 0; // Green
      }
      else
      {
         STLineBuffer[i] = DownLevelBuffer[i];
         ColorBuffer[i] = 1; // Red
      }
   }
   
   return(rates_total);
}
//+------------------------------------------------------------------+
