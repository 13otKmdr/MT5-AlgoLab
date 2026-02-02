//+------------------------------------------------------------------+
//|                                                ModularFilter.mq5 |
//|                                      Copyright 2025, Quant Advisor|
//|                                                                  |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Quant Advisor"
#property link      "https://github.com/13otkmdr"
#property version   "1.00"
#property description "Modular Filter - Adaptive Moving Average for NNFX"
#property indicator_chart_window
#property indicator_buffers 4
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "Modular Filter"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Inputs (Matches signature in Indicators.mqh)
input int              Length      = 14;    // Length
input double           Beta        = 0.8;   // Beta (0.0 - 1.0)
input bool             Feedback    = false; // Feedback Mode
input double           Z           = 0.5;   // Feedback Weighting (0.0 - 1.0)
input ENUM_APPLIED_PRICE InpPrice  = PRICE_CLOSE; // Source Price

//--- Indicator Buffers
double BufferMF[]; // Output
double BufferB[];  // Internal State B
double BufferC[];  // Internal State C
double BufferOS[]; // Internal State OS

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Indicator Buffers Mapping
   SetIndexBuffer(0, BufferMF, INDICATOR_DATA);
   SetIndexBuffer(1, BufferB, INDICATOR_CALCULATIONS);
   SetIndexBuffer(2, BufferC, INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, BufferOS, INDICATOR_CALCULATIONS);

   //--- Plot properties
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, Length);
   
   //--- Name
   string short_name = StringFormat("ModularFilter(%d, %.1f, %s, %.1f)", Length, Beta, Feedback ? "On" : "Off", Z);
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
   if(rates_total < Length + 1)
      return(0);

   int start = prev_calculated - 1;
   if(start < 1) start = 1;

   //--- Calculate Alpha
   double alpha = 2.0 / (Length + 1.0);

   //--- Main Loop
   for(int i = start; i < rates_total; i++)
   {
      // Get Source Price based on input enum
      double src = GetPrice(i, InpPrice, open, high, low, close);
      
      // 1. Calculate 'a' (Input with optional Feedback)
      // If Feedback is ON, mix current source with previous Result (BufferMF)
      double prevTS = BufferMF[i-1];
      // On first bar, initialize with src to avoid garbage
      if(i == 1) prevTS = src; 
      
      double a = Feedback ? (Z * src + (1.0 - Z) * prevTS) : src;

      // 2. Calculate 'b' (Upper Adaptive Band logic)
      double prevB = BufferB[i-1];
      if(i == 1) prevB = src;
      
      double emaB = alpha * a + (1.0 - alpha) * prevB;
      double b = (a > emaB) ? a : emaB;
      BufferB[i] = b;

      // 3. Calculate 'c' (Lower Adaptive Band logic)
      double prevC = BufferC[i-1];
      if(i == 1) prevC = src;
      
      double emaC = alpha * a + (1.0 - alpha) * prevC;
      double c = (a < emaC) ? a : emaC;
      BufferC[i] = c;

      // 4. Calculate 'os' (Oscillator State)
      // 1 = Bullish/High state, 0 = Bearish/Low state
      double os = BufferOS[i-1];
      if(a == b) os = 1.0;
      else if(a == c) os = 0.0;
      BufferOS[i] = os;

      // 5. Calculate Final Filter Value (ts)
      double upper = Beta * b + (1.0 - Beta) * c;
      double lower = Beta * c + (1.0 - Beta) * b;
      
      double ts = (os == 1.0) ? upper : lower;
      
      BufferMF[i] = ts;
   }

   return(rates_total);
}

//+------------------------------------------------------------------+
//| Helper: Get Price by Enum                                        |
//+------------------------------------------------------------------+
double GetPrice(int index, ENUM_APPLIED_PRICE type, const double &open[], const double &high[], const double &low[], const double &close[])
{
   switch(type)
   {
      case PRICE_CLOSE: return close[index];
      case PRICE_OPEN:  return open[index];
      case PRICE_HIGH:  return high[index];
      case PRICE_LOW:   return low[index];
      case PRICE_MEDIAN: return (high[index] + low[index]) / 2.0;
      case PRICE_TYPICAL: return (high[index] + low[index] + close[index]) / 3.0;
      case PRICE_WEIGHTED: return (high[index] + low[index] + 2 * close[index]) / 4.0;
      default: return close[index];
   }
}
//+------------------------------------------------------------------+