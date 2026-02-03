//+------------------------------------------------------------------+
//|                                                          KDJ.mq5 |
//|                                      Converted from Pine Script  |
//+------------------------------------------------------------------+
#property copyright "Gemini"
#property link      ""
#property version   "1.10"
#property indicator_separate_window
#property indicator_buffers 4
#property indicator_plots   2

//--- Plot "avg(K,D)"
#property indicator_label1  "Avg(K,D)"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrOrange
#property indicator_style1  STYLE_SOLID
#property indicator_width1  1

//--- Plot "J"
#property indicator_label2  "J"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrMagenta
#property indicator_style2  STYLE_SOLID
#property indicator_width2  1

//--- Inputs (to match Settings.mqh)
input int length_KDJ = 9; // period
input int signal_KDJ = 3; // signal

//--- Buffers
double         AvgBuffer[]; // Plot 1 (Avg of K and D)
double         JBuffer[];   // Plot 2 (J)
double         KBuffer[];   // Calculation Buffer
double         DBuffer[];   // Calculation Buffer

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Indicator Buffers mapping
   SetIndexBuffer(0, AvgBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, JBuffer,   INDICATOR_DATA);
   SetIndexBuffer(2, KBuffer,   INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, DBuffer,   INDICATOR_CALCULATIONS);

   //--- Sets
   int draw_begin = length_KDJ + signal_KDJ;
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, draw_begin);
   PlotIndexSetInteger(1, PLOT_DRAW_BEGIN, draw_begin);
   
   //--- Name
   IndicatorSetString(INDICATOR_SHORTNAME, "KDJ (" + string(length_KDJ) + "," + string(signal_KDJ) + ")");
   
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
   //--- Check for insufficient data
   if(rates_total < length_KDJ + signal_KDJ)
      return(0);

   int start;
   
   //--- Initialize calculations
   if(prev_calculated == 0)
   {
      start = length_KDJ; 
      KBuffer[start-1] = 50.0; 
      DBuffer[start-1] = 50.0;
   }
   else
   {
      start = prev_calculated - 1;
   }

   //--- Main Calculation Loop
   for(int i = start; i < rates_total; i++)
   {
      // 1. Calculate Highest High and Lowest Low over Length
      double hi = high[i];
      double lo = low[i];
      for(int k=1; k<length_KDJ; k++)
      {
         if(high[i-k] > hi) hi = high[i-k];
         if(low[i-k] < lo) lo = low[i-k];
      }
      
      // 2. Calculate Raw K (RSV)
      double rsv = 0.0;
      if(hi - lo != 0)
         rsv = 100 * ((close[i] - lo) / (hi - lo));
      else
         rsv = 50.0;

      // 3. Calculate K (pK) using SMMA (equivalent to Pine's rma)
      double prev_k = (i > 0) ? KBuffer[i-1] : 50.0;
      KBuffer[i] = (rsv + (signal_KDJ - 1) * prev_k) / signal_KDJ;
      
      // 4. Calculate D (pD) using SMMA on K
      double prev_d = (i > 0) ? DBuffer[i-1] : 50.0;
      DBuffer[i] = (KBuffer[i] + (signal_KDJ - 1) * prev_d) / signal_KDJ;

      // 5. Calculate J (pJ)
      JBuffer[i] = 3 * KBuffer[i] - 2 * DBuffer[i];
      
      // 6. Fill Average Buffer
      AvgBuffer[i] = (KBuffer[i] + DBuffer[i]) / 2.0;
   }

   return(rates_total);
}
//+------------------------------------------------------------------+
