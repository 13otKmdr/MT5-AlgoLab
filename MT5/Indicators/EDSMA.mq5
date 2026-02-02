//+------------------------------------------------------------------+
//|                                                        EDSMA.mq5 |
//|                                        No Nonsense Forex Builder |
//|                                      https://nnfx-builder.com    |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property link      "https://gemini.google.com"
#property version   "1.00"
#property description "Ehlers Dynamic Smoothed Moving Average"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "EDSMA"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrOrange
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Enums
enum ENUM_SSF_POLES
  {
   POLES_2, // 2 Poles
   POLES_3  // 3 Poles
  };

//--- Inputs
input int              InpLength     = 14;          // Length
input int              InpSSFLength  = 20;          // Super Smoother Length
input ENUM_SSF_POLES   InpSSFPoles   = POLES_2;     // Super Smoother Poles
input ENUM_APPLIED_PRICE InpPrice    = PRICE_CLOSE; // Applied Price

//--- Indicator Buffers
double BufferEDSMA[];
double BufferSSF[];   // Internal Super Smoother calculation

//--- Global variables for Super Smoother coefficients
double c1, c2, c3, c4;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   //--- Mapping buffers
   SetIndexBuffer(0, BufferEDSMA, INDICATOR_DATA);
   SetIndexBuffer(1, BufferSSF, INDICATOR_CALCULATIONS);

   //--- Plot properties
   PlotIndexSetString(0, PLOT_LABEL, "EDSMA");
   PlotIndexSetInteger(0, PLOT_DRAW_BEGIN, InpLength);

   //--- Pre-calculate Coefficients based on Poles
   double pi = 3.14159265358979323846;
   double arg;

   if(InpSSFPoles == POLES_2)
     {
      arg = 1.414 * pi / InpSSFLength;
      double a1 = MathExp(-arg);
      double b1 = 2.0 * a1 * MathCos(arg);
      c2 = b1;
      c3 = -a1 * a1;
      c1 = 1.0 - c2 - c3;
     }
   else // POLES_3
     {
      arg = pi / InpSSFLength;
      double a1 = MathExp(-arg);
      double b1 = 2.0 * a1 * MathCos(1.738 * arg);
      double c1_p = a1 * a1;
      c2 = b1 + c1_p;
      c3 = -(c1_p + b1 * c1_p);
      c4 = c1_p * c1_p;
      c1 = 1.0 - c2 - c3 - c4;
     }

   string short_name = StringFormat("EDSMA(%d, %d)", InpLength, InpSSFLength);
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
   if(rates_total < MathMax(InpLength, InpSSFLength) + 5)
      return(0);

   int start = prev_calculated - 1;
   if(start < 5) start = 5;

   //--- Main Loop
   for(int i = start; i < rates_total; i++)
     {
      double price = GetPrice(i, open, high, low, close);
      
      // 1. Calculate Super Smoother Filter (SSF)
      double ssf = 0.0;
      if(InpSSFPoles == POLES_2)
        {
         double prevPrice = GetPrice(i-1, open, high, low, close);
         ssf = c1 * (price + prevPrice) / 2.0 + c2 * BufferSSF[i-1] + c3 * BufferSSF[i-2];
        }
      else // POLES_3
        {
         ssf = c1 * price + c2 * BufferSSF[i-1] + c3 * BufferSSF[i-2] + c4 * BufferSSF[i-3];
        }
      BufferSSF[i] = ssf;

      // 2. Calculate Standard Deviation of SSF
      // (Simplified rolling stdev over 'InpLength')
      double sum = 0.0;
      double sum_sq = 0.0;
      
      for(int k = 0; k < InpLength; k++)
        {
         double val = BufferSSF[i-k];
         sum += val;
         sum_sq += val * val;
        }
      
      double mean = sum / InpLength;
      double variance = (sum_sq / InpLength) - (mean * mean);
      double stdev = (variance > 0) ? MathSqrt(variance) : 0.0;

      // 3. Calculate Dynamic Alpha
      double scaledFilter = (stdev != 0) ? (ssf / stdev) : 0;
      double alpha = 5.0 * MathAbs(scaledFilter) / InpLength;
      
      // 4. Calculate EDSMA (Exponential Moving Average with dynamic alpha)
      double prevEDSMA = BufferEDSMA[i-1];
      if(i == 5) prevEDSMA = price; // Init
      
      BufferEDSMA[i] = alpha * price + (1.0 - alpha) * prevEDSMA;
     }

   return(rates_total);
  }

//+------------------------------------------------------------------+
//| Helper: Get Price                                                |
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