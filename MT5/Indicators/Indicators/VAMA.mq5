//+------------------------------------------------------------------+
//|                                                         VAMA.mq5 |
//|                                  Copyright 2025, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Example"
#property link      "https://www.mql5.com"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1

//--- Plot VAMA
#property indicator_label1  "VAMA"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrOrange
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Input Parameters
input int              InpPeriod = 21;          // Period
input ENUM_APPLIED_PRICE InpPrice = PRICE_CLOSE; // Applied Price
input bool             InpUseRealVolume = false;// Use Real Volume (Stocks)? (False = Tick Volume)

//--- Indicator Buffers
double         VAMABuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
//--- Set indicator buffers
   SetIndexBuffer(0, VAMABuffer, INDICATOR_DATA);
   
//--- Set plot label
   string volType = InpUseRealVolume ? "Real" : "Tick";
   PlotIndexSetString(0, PLOT_LABEL, "VAMA(" + IntegerToString(InpPeriod) + "," + volType + ")");
   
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

   //--- Start calculation index
   int start;
   if(prev_calculated == 0)
      start = InpPeriod; // Start after the first full period is available
   else
      start = prev_calculated - 1;

   //--- Loop through bars
   for(int i = start; i < rates_total; i++)
     {
      double sum_pv = 0.0; // Sum of Price * Volume
      double sum_v  = 0.0; // Sum of Volume

      //--- Summation Loop (Lookback)
      for(int k = 0; k < InpPeriod; k++)
        {
         int index = i - k;
         
         // Select Volume Type (Tick or Real)
         long vol = InpUseRealVolume ? volume[index] : tick_volume[index];
         
         // Get Price
         double price = GetPrice(index, open, high, low, close);

         // Accumulate
         sum_pv += price * (double)vol;
         sum_v  += (double)vol;
        }

      //--- Calculate VAMA
      if(sum_v != 0)
         VAMABuffer[i] = sum_pv / sum_v;
      else
         VAMABuffer[i] = GetPrice(i, open, high, low, close); // Fallback if no volume (rare)
     }

   return(rates_total);
  }
//+------------------------------------------------------------------+