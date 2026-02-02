//+------------------------------------------------------------------+
//|                                                        Aroon.mq5 |
//|                                            NNFX C1 - Aroon Osc   |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "1.00"
#property description "Aroon Up/Down"
#property indicator_separate_window
#property indicator_buffers 2
#property indicator_plots   2

//--- Plot settings
#property indicator_label1  "Aroon Up"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrLime
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

#property indicator_label2  "Aroon Down"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Inputs
input int InpPeriod = 14; // Period

//--- Buffers
double UpBuffer[];
double DownBuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0, UpBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, DownBuffer, INDICATOR_DATA);
   
   PlotIndexSetString(0, PLOT_LABEL, "Aroon Up");
   PlotIndexSetString(1, PLOT_LABEL, "Aroon Down");
   
   IndicatorSetString(INDICATOR_SHORTNAME, "Aroon(" + IntegerToString(InpPeriod) + ")");
   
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
   if(rates_total < InpPeriod) return(0);

   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   for(int i = start; i < rates_total; i++)
   {
      // We look back 'InpPeriod' bars. 
      // Ensure we have enough history for the lookback.
      if (i < InpPeriod) {
         UpBuffer[i] = 0;
         DownBuffer[i] = 0;
         continue;
      }

      int highest_idx = 0;
      int lowest_idx = 0;
      double max_high = -DBL_MAX;
      double min_low  = DBL_MAX;

      // Find highest high and lowest low over the period
      // Note: We search from (i - InpPeriod) to i
      // The formula usually considers the distance from the *current* bar to the extreme.
      
      for(int k = 0; k <= InpPeriod; k++)
      {
         int idx = i - k;
         if(high[idx] > max_high) {
            max_high = high[idx];
            highest_idx = k; // Distance from current bar 'i'
         }
         if(low[idx] < min_low) {
            min_low = low[idx];
            lowest_idx = k; // Distance from current bar 'i'
         }
      }

      // Aroon Formula: ((Period - Distance) / Period) * 100
      UpBuffer[i]   = ((double)(InpPeriod - highest_idx) / InpPeriod) * 100.0;
      DownBuffer[i] = ((double)(InpPeriod - lowest_idx) / InpPeriod) * 100.0;
   }
   
   return(rates_total);
}
//+------------------------------------------------------------------+