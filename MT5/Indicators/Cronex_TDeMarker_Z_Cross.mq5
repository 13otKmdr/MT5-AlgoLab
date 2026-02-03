//+------------------------------------------------------------------+
//|                                   Cronex_TDeMarker_Z_Cross.mq5 |
//|                                      NNFX C1 - Cronex T DeM      |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "1.00"
#property description "Cronex T DeMarker (Composite Zero Cross)"
#property indicator_separate_window
#property indicator_buffers 1
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "TDeMarker"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2
#property indicator_level1  0.0

//--- Inputs
input int InpLength = 24;  // Length
input int InpStep   = 4;   // Step

//--- Buffers
double ValBuffer[];

//--- Handles
int hDeM1, hDeM2, hDeM3, hDeM4;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0, ValBuffer, INDICATOR_DATA);
   PlotIndexSetString(0, PLOT_LABEL, "TDeM");
   
   // Initialize 4 DeMarker handles with stepped periods
   hDeM1 = iDeMarker(_Symbol, _Period, InpLength);
   hDeM2 = iDeMarker(_Symbol, _Period, InpLength + InpStep);
   hDeM3 = iDeMarker(_Symbol, _Period, InpLength + InpStep * 2);
   hDeM4 = iDeMarker(_Symbol, _Period, InpLength + InpStep * 3);
   
   if(hDeM1 == INVALID_HANDLE || hDeM2 == INVALID_HANDLE || 
      hDeM3 == INVALID_HANDLE || hDeM4 == INVALID_HANDLE)
   {
      Print("Failed to create DeMarker handles");
      return(INIT_FAILED);
   }
   
   IndicatorSetString(INDICATOR_SHORTNAME, StringFormat("Cronex_TDeM(%d,%d)", InpLength, InpStep));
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
   int max_period = InpLength + InpStep * 3;
   if(rates_total < max_period) return(0);

   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   // Copy data from handles
   double d1[], d2[], d3[], d4[];
   int to_copy = rates_total - start;
   
   if(CopyBuffer(hDeM1, 0, start, to_copy, d1) < to_copy) return(0);
   if(CopyBuffer(hDeM2, 0, start, to_copy, d2) < to_copy) return(0);
   if(CopyBuffer(hDeM3, 0, start, to_copy, d3) < to_copy) return(0);
   if(CopyBuffer(hDeM4, 0, start, to_copy, d4) < to_copy) return(0);

   for(int i = 0; i < to_copy; i++)
   {
      // TV Logic: (DeM1 + DeM2 + DeM3 + DeM4) * 100 / 4 - 50
      double sum = d1[i] + d2[i] + d3[i] + d4[i];
      ValBuffer[start + i] = (sum * 100.0 / 4.0) - 50.0;
   }
   
   return(rates_total);
}
//+------------------------------------------------------------------+