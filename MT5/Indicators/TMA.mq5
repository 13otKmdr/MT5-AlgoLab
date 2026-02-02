//+------------------------------------------------------------------+
//|                                                          TMA.mq5 |
//|                                  Copyright 2025, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Example"
#property link      "https://www.mql5.com"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 2
#property indicator_plots   1

//--- Plot TMA
#property indicator_label1  "TMA"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Input Parameters
input int              InpPeriod = 21;          // Period
input ENUM_APPLIED_PRICE InpPrice = PRICE_CLOSE; // Applied Price

//--- Indicator Buffers
double         TMABuffer[];   // Final TMA values (Visible)
double         SMABuffer[];   // Intermediate SMA values (Hidden calculation)

//--- Global variables for calculation lengths
int            len1, len2;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
//--- Set indicator buffers
   SetIndexBuffer(0, TMABuffer, INDICATOR_DATA);
   SetIndexBuffer(1, SMABuffer, INDICATOR_CALCULATIONS);

//--- Calculate the two half-periods for double smoothing
   // Standard TMA splits the period into two roughly equal halves.
   // If Period is even: N/2 and (N/2)+1
   // If Period is odd: (N+1)/2 and (N+1)/2
   
   len1 = (InpPeriod + 1) / 2;
   len2 = (InpPeriod / 2) + 1;

//--- Set plot label
   PlotIndexSetString(0, PLOT_LABEL, "TMA(" + IntegerToString(InpPeriod) + ")");
   
//--- Set draw begin (don't draw garbage lines at the start)
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, InpPeriod);
   
//--- Set precision
   IndicatorSetInteger(INDICATOR_DIGITS, _Digits);

   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Helper: Get Price based on Enum                                  |
//+------------------------------------------------------------------+
double GetPrice(int index, const double &open[], const double &high[], const double &low[], const double &close[])
  {
   switch(InpPrice)
     {
      case PRICE_CLOSE:    return close[index];
      case PRICE_OPEN:     return open[index];
      case PRICE_HIGH:     return high[index];
      case PRICE_LOW:      return low[index];
      case PRICE_MEDIAN:   return (high[index] + low[index]) / 2.0;
      case PRICE_TYPICAL:  return (high[index] + low[index] + close[index]) / 3.0;
      case PRICE_WEIGHTED: return (high[index] + low[index] + 2.0 * close[index]) / 4.0;
      default:             return close[index];
     }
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
   if(rates_total < InpPeriod)
      return(0);

   //--- STEP 1: Calculate First SMA (Simple Moving Average of Price)
   //----------------------------------------------------------------
   int start1;
   if(prev_calculated == 0)
      start1 = len1 - 1; 
   else
      start1 = prev_calculated - 1;

   for(int i = start1; i < rates_total; i++)
     {
      double sum = 0.0;
      for(int k = 0; k < len1; k++)
        {
         sum += GetPrice(i - k, open, high, low, close);
        }
      SMABuffer[i] = sum / len1;
     }

   //--- STEP 2: Calculate TMA (Simple Moving Average of the SMABuffer)
   //------------------------------------------------------------------
   int start2;
   if(prev_calculated == 0)
      start2 = InpPeriod - 1; // Must start later to account for double lag
   else
      start2 = prev_calculated - 1;

   for(int i = start2; i < rates_total; i++)
     {
      double sum = 0.0;
      for(int k = 0; k < len2; k++)
        {
         // We average the PREVIOUSLY calculated SMABuffer
         sum += SMABuffer[i - k];
        }
      TMABuffer[i] = sum / len2;
     }

   return(rates_total);
  }
//+------------------------------------------------------------------+