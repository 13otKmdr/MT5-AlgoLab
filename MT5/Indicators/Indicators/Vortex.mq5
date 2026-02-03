//+------------------------------------------------------------------+
//|                                                       Vortex.mq5 |
//|                                      NNFX Vortex Indicator (VI)  |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "1.00"
#property description "Vortex Indicator"
#property indicator_separate_window
#property indicator_buffers 2
#property indicator_plots   2

//--- Plot settings
#property indicator_label1  "VI+"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrGreen
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

#property indicator_label2  "VI-"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Inputs
input int InpPeriod = 14; // Period

//--- Buffers
double VIPBuffer[];
double VIMBuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0, VIPBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, VIMBuffer, INDICATOR_DATA);
   
   PlotIndexSetString(0, PLOT_LABEL, "VI+");
   PlotIndexSetString(1, PLOT_LABEL, "VI-");
   
   IndicatorSetString(INDICATOR_SHORTNAME, "Vortex(" + IntegerToString(InpPeriod) + ")");
   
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
   if(start < 1) start = 1;

   for(int i = start; i < rates_total; i++)
   {
      double sumTR = 0.0;
      double sumVMPlus = 0.0;
      double sumVMMinus = 0.0;

      // Summation loop for the Period
      for(int k = 0; k < InpPeriod; k++)
      {
         int idx = i - k;
         if(idx < 1) break;

         double h = high[idx];
         double l = low[idx];
         double pc = close[idx-1];
         double ph = high[idx-1];
         double pl = low[idx-1];

         // True Range
         double tr = MathMax(h - l, MathMax(MathAbs(h - pc), MathAbs(l - pc)));
         
         // VM+ and VM-
         double vmPlus = MathAbs(h - pl);
         double vmMinus = MathAbs(l - ph);

         sumTR += tr;
         sumVMPlus += vmPlus;
         sumVMMinus += vmMinus;
      }

      if(sumTR > 0)
      {
         VIPBuffer[i] = sumVMPlus / sumTR;
         VIMBuffer[i] = sumVMMinus / sumTR;
      }
      else
      {
         VIPBuffer[i] = 0.0;
         VIMBuffer[i] = 0.0;
      }
   }
   return(rates_total);
}