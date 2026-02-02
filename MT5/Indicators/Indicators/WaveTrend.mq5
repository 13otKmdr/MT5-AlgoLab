//+------------------------------------------------------------------+
//|                                                    WaveTrend.mq5 |
//|                                    Converted from Pine by Gemini |
//|                                             Original by LazyBear |
//+------------------------------------------------------------------+
#property copyright "LazyBear (Ported by Gemini)"
#property link      "https://www.tradingview.com/script/2KE8wTuF-Indicator-WaveTrend-Oscillator-WT/"
#property version   "1.00"
#property indicator_separate_window

//--- Buffers and Plots
#property indicator_buffers 7    // 3 visible, 4 for calculations
#property indicator_plots   3

//--- Plot 1: Histogram (Difference)
#property indicator_label1  "WT Diff"
#property indicator_type1   DRAW_HISTOGRAM
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Plot 2: WT1 (Main Line)
#property indicator_label2  "WT1"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrLimeGreen
#property indicator_style2  STYLE_SOLID
#property indicator_width2  1

//--- Plot 3: WT2 (Signal Line)
#property indicator_label3  "WT2"
#property indicator_type3   DRAW_LINE
#property indicator_color3  clrRed
#property indicator_style3  STYLE_DOT
#property indicator_width3  1

//--- Levels
#property indicator_level1 60
#property indicator_level2 53
#property indicator_level3 -53
#property indicator_level4 -60
#property indicator_levelcolor clrGray
#property indicator_levelstyle STYLE_DOT

//--- Inputs
input int wt_n1 = 10; // Channel Length
input int wt_n2 = 21; // Average Length
input int wt_s  = 4;  // Signal Length

//--- Global Buffers
double         BufDiff[];    // Output: Histogram
double         BufWT1[];     // Output: Green Line
double         BufWT2[];     // Output: Red Dotted Line
double         BufESA[];     // Calc: EMA of AP
double         BufD[];       // Calc: EMA of Abs Diff
double         BufCI[];      // Calc: Channel Index
double         BufAP[];      // Calc: Typical Price

//+------------------------------------------------------------------+
//| Custom Indicator Initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Mapping Buffers
   SetIndexBuffer(0, BufDiff, INDICATOR_DATA);
   SetIndexBuffer(1, BufWT1, INDICATOR_DATA);
   SetIndexBuffer(2, BufWT2, INDICATOR_DATA);
   SetIndexBuffer(3, BufESA, INDICATOR_CALCULATIONS);
   SetIndexBuffer(4, BufD, INDICATOR_CALCULATIONS);
   SetIndexBuffer(5, BufCI, INDICATOR_CALCULATIONS);
   SetIndexBuffer(6, BufAP, INDICATOR_CALCULATIONS);
   
   IndicatorSetString(INDICATOR_SHORTNAME, StringFormat("WaveTrend(%d,%d,%d)", wt_n1, wt_n2, wt_s));

   //--- Setting output names
   PlotIndexSetString(0, PLOT_LABEL, "WT Diff");
   PlotIndexSetString(1, PLOT_LABEL, "WT1");
   PlotIndexSetString(2, PLOT_LABEL, "WT2");

   //--- Set Empty Values (to avoid drawing garbage at start)
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);
   PlotIndexSetDouble(1, PLOT_EMPTY_VALUE, 0.0);
   PlotIndexSetDouble(2, PLOT_EMPTY_VALUE, 0.0);

   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Custom Indicator Iteration function                              |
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
   if (rates_total < wt_n1 + wt_n2) return(0);

   int limit;
   
   //--- 1. Calculate Typical Price (AP)
   // We iterate the whole range or just new bars
   if (prev_calculated == 0) limit = 0;
   else limit = prev_calculated - 1;

   for (int i = limit; i < rates_total; i++)
   {
      BufAP[i] = (high[i] + low[i] + close[i]) / 3.0;
   }

   //--- 2. Calculate ESA (EMA of AP)
   // Alpha for EMA = 2 / (N + 1)
   double alphaESA = 2.0 / (wt_n1 + 1.0);
   
   if (prev_calculated == 0)
   {
      BufESA[0] = BufAP[0]; // Initialize first value
      limit = 1;
   }
   else limit = prev_calculated - 1;

   for (int i = limit; i < rates_total; i++)
   {
      BufESA[i] = alphaESA * BufAP[i] + (1.0 - alphaESA) * BufESA[i-1];
   }

   //--- 3. Calculate D (EMA of Abs(AP - ESA))
   // Uses same length (n1) so same Alpha
   if (prev_calculated == 0)
   {
      BufD[0] = MathAbs(BufAP[0] - BufESA[0]);
      limit = 1;
   }
   else limit = prev_calculated - 1;

   for (int i = limit; i < rates_total; i++)
   {
      double diff = MathAbs(BufAP[i] - BufESA[i]);
      BufD[i] = alphaESA * diff + (1.0 - alphaESA) * BufD[i-1];
   }

   //--- 4. Calculate CI (Channel Index)
   // ci = (ap - esa) / (0.015 * d)
   if (prev_calculated == 0) limit = 0;
   else limit = prev_calculated - 1;

   for (int i = limit; i < rates_total; i++)
   {
      double div = 0.015 * BufD[i];
      if (div == 0.0) BufCI[i] = 0.0;
      else BufCI[i] = (BufAP[i] - BufESA[i]) / div;
   }

   //--- 5. Calculate TCI / WT1 (EMA of CI)
   // This uses n2
   double alphaTCI = 2.0 / (wt_n2 + 1.0);

   if (prev_calculated == 0)
   {
      BufWT1[0] = BufCI[0];
      limit = 1;
   }
   else limit = prev_calculated - 1;

   for (int i = limit; i < rates_total; i++)
   {
      BufWT1[i] = alphaTCI * BufCI[i] + (1.0 - alphaTCI) * BufWT1[i-1];
   }

   //--- 6. Calculate WT2 (SMA of WT1)
   // Uses signal length
   if (prev_calculated == 0) limit = wt_s;
   else limit = prev_calculated - 1;

   for (int i = limit; i < rates_total; i++)
   {
      double sum = 0.0;
      for (int k = 0; k < wt_s; k++)
      {
         sum += BufWT1[i-k];
      }
      BufWT2[i] = sum / wt_s;
      
      // Calculate Difference (Histogram)
      BufDiff[i] = BufWT1[i] - BufWT2[i];
   }

   return(rates_total);
}
//+------------------------------------------------------------------+
