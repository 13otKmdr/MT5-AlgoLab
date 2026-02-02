//+------------------------------------------------------------------+
//|                                                    Coppock.mq5 |
//|                                     Copyright 2025, Gemini AI    |
//|                                      Based on code by Alex Orekhov|
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Gemini AI"
#property link      "https://www.mql5.com"
#property version   "1.10"
#property description "Coppock Curve (for NNFX)"

//--- Indicator Settings
#property indicator_separate_window
#property indicator_buffers 3
#property indicator_plots   1

//--- Plot settings
#property indicator_type1   DRAW_COLOR_LINE
#property indicator_color1  clrLimeGreen, clrRed
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2
#property indicator_label1  "Coppock Curve"

//--- Zero Line
#property indicator_level1 0.0
#property indicator_levelcolor clrGray
#property indicator_levelstyle STYLE_DOT

//--- Inputs (to match Settings.mqh)
input int coppock_curve_wma_length     = 10; // WMA Length
input int coppock_curve_longRoCLength  = 14; // Long RoC Length
input int coppock_curve_shortRoCLength = 11; // Short RoC Length

//--- Buffers
double CoppockBuffer[];
double ColorBuffer[];
double RawSumBuffer[]; // Intermediate buffer for ROC sum

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Mapping buffers
   SetIndexBuffer(0, CoppockBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, ColorBuffer,   INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2, RawSumBuffer,  INDICATOR_CALCULATIONS);

   //--- Setting plot properties
   int max_roc = MathMax(coppock_curve_longRoCLength, coppock_curve_shortRoCLength);
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, max_roc + coppock_curve_wma_length);
   
   //--- Setting Data Window Name
   IndicatorSetString(INDICATOR_SHORTNAME, StringFormat("Coppock(%d,%d,%d)", coppock_curve_longRoCLength, coppock_curve_shortRoCLength, coppock_curve_wma_length));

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
   //--- Validate minimum data requirements
   int max_roc = MathMax(coppock_curve_longRoCLength, coppock_curve_shortRoCLength);
   if(rates_total < max_roc + coppock_curve_wma_length)
      return(0);

   //--- Determine calculation start point
   int start = prev_calculated > 0 ? prev_calculated - 1 : max_roc;

   //--- Main Loop
   for(int i = start; i < rates_total; i++)
   {
      // 1. Get the close price (source is hardcoded as per Pine Script)
      double current_price    = close[i];
      double price_long_ago  = close[i - coppock_curve_longRoCLength];
      double price_short_ago = close[i - coppock_curve_shortRoCLength];

      // 2. Calculate ROC (Rate of Change)
      // Original Pine Script uses roc(), which is ((source/source[length]) - 1) * 100
      // We will use that formula.
      double roc_long = (price_long_ago != 0) ? ((current_price / price_long_ago) - 1) * 100 : 0;
      double roc_short = (price_short_ago != 0) ? ((current_price / price_short_ago) - 1) * 100 : 0;

      // 3. Store the Sum (ROC Long + ROC Short) in intermediate buffer
      RawSumBuffer[i] = roc_long + roc_short;
   }
   
   // We must calculate the WMA in a separate loop after all RawSumBuffer values are ready.
   int wma_start = prev_calculated > 0 ? prev_calculated - 1 : max_roc + coppock_curve_wma_length -1;
   
   for(int i = wma_start; i < rates_total; i++)
   {
       // 4. Calculate WMA (Weighted Moving Average) of the Sum
       double sum_weighted = 0.0;
       int weight_sum = 0;
       
       for(int w = 0; w < coppock_curve_wma_length; w++)
       {
          int weight = coppock_curve_wma_length - w;
          sum_weighted += RawSumBuffer[i-w] * weight;
          weight_sum += weight;
       }

       if(weight_sum > 0)
          CoppockBuffer[i] = sum_weighted / weight_sum;
       else
          CoppockBuffer[i] = 0.0;

       // 5. Set Color logic
       ColorBuffer[i] = (CoppockBuffer[i] > 0) ? 0.0 : 1.0;
   }

   return(rates_total);
}
//+------------------------------------------------------------------+
