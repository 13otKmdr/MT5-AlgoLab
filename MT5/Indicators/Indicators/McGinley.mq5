//+------------------------------------------------------------------+
//|                                                     McGinley.mq5 |
//|                                        No Nonsense Forex Builder |
//|                                      https://nnfx-builder.com    |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property link      "https://gemini.google.com"
#property version   "1.00"
#property description "McGinley Dynamic Indicator for NNFX"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "McGinley"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrMagenta
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Input Parameters
input int              InpPeriod = 14;          // Period (N)
input ENUM_APPLIED_PRICE InpPrice  = PRICE_CLOSE; // Applied Price

//--- Indicator Buffers
double McGinleyBuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   //--- Mapping buffers
   SetIndexBuffer(0, McGinleyBuffer, INDICATOR_DATA);
   
   //--- Plot properties
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, 1);
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);
   
   //--- Short name for Data Window
   string short_name = StringFormat("McGinley(%d)", InpPeriod);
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
   //--- Check for data
   if(rates_total < 2)
      return(0);

   //--- Start index
   int start = prev_calculated - 1;
   if(start < 1)
     {
      start = 1;
      // Initialize first value with the price itself to avoid division by zero
      McGinleyBuffer[0] = GetPrice(0, open, high, low, close); 
     }

   //--- Main calculation loop
   for(int i = start; i < rates_total; i++)
     {
      double price = GetPrice(i, open, high, low, close);
      double prevMG = McGinleyBuffer[i-1];

      // Avoid division by zero
      if(prevMG == 0.0) prevMG = price;

      // McGinley Formula
      // MG = MG[1] + (Price - MG[1]) / (N * (Price / MG[1])^4)
      double ratio = price / prevMG;
      double divisor = InpPeriod * MathPow(ratio, 4);
      
      // Safety check for divisor to prevent explosion if price gaps massively
      if(divisor == 0) divisor = 1.0; 

      McGinleyBuffer[i] = prevMG + (price - prevMG) / divisor;
     }

   return(rates_total);
  }

//+------------------------------------------------------------------+
//| Helper to get price based on input selection                     |
//+------------------------------------------------------------------+
double GetPrice(int index, const double &open[], const double &high[], 
                const double &low[], const double &close[])
  {
   switch(InpPrice)
     {
      case PRICE_CLOSE:    return close[index];
      case PRICE_OPEN:     return open[index];
      case PRICE_HIGH:     return high[index];
      case PRICE_LOW:      return low[index];
      case PRICE_MEDIAN:   return (high[index] + low[index]) / 2.0;
      case PRICE_TYPICAL:  return (high[index] + low[index] + close[index]) / 3.0;
      case PRICE_WEIGHTED: return (high[index] + low[index] + close[index] * 2.0) / 4.0;
     }
   return close[index];
  }
//+------------------------------------------------------------------+