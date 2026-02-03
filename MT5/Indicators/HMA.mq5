//+------------------------------------------------------------------+
//|                                            HullMovingAverage.mq5 |
//|                                                      User Helper |
//|                                       https://www.mql5.com       |
//+------------------------------------------------------------------+
#property copyright "User Helper"
#property link      "https://www.mql5.com"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 2
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "HMA"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Input parameters
input int      InpPeriod = 21;         // Period
input ENUM_APPLIED_PRICE InpPrice = PRICE_CLOSE; // Applied Price

//--- Indicator buffers
double         BufferHMA[];
double         BufferTemp[]; // Intermediate buffer for (2*WMA(n/2) - WMA(n))

//--- Global variables for calculation
int            periodHalf;
int            periodSqrt;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   //--- Validate inputs
   if(InpPeriod < 2)
     {
      Print("Period must be at least 2");
      return(INIT_FAILED);
     }

   //--- Set up buffers
   SetIndexBuffer(0, BufferHMA, INDICATOR_DATA);
   SetIndexBuffer(1, BufferTemp, INDICATOR_CALCULATIONS);

   //--- Plot labels
   PlotIndexSetString(0, PLOT_LABEL, "HMA(" + IntegerToString(InpPeriod) + ")");
   
   //--- Pre-calculate integer periods
   periodHalf = (int)MathFloor(InpPeriod / 2);
   periodSqrt = (int)MathFloor(MathSqrt(InpPeriod));

   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Custom indicator iteration function                              |
//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const int begin,
                const double &price[])
  {
   //--- Check for insufficient data
   if(rates_total < InpPeriod + periodSqrt)
      return(0);

   //--- Define start index
   int start;
   if(prev_calculated == 0)
      start = InpPeriod; // Start after enough data for the largest WMA
   else
      start = prev_calculated - 1;

   //--- Main loop
   for(int i = start; i < rates_total && !IsStopped(); i++)
     {
      // 1. Calculate WMA(n/2)
      double wmaHalf = GetWMA(i, periodHalf, price);

      // 2. Calculate WMA(n)
      double wmaFull = GetWMA(i, InpPeriod, price);

      // 3. Store raw diff in hidden buffer: 2 * WMA(n/2) - WMA(n)
      BufferTemp[i] = 2 * wmaHalf - wmaFull;

      // 4. Calculate final HMA: WMA(sqrt(n)) of the temp buffer
      // We can only do this if we have enough history in BufferTemp
      if(i >= InpPeriod + periodSqrt)
        {
         BufferHMA[i] = GetWMA_OnBuffer(i, periodSqrt, BufferTemp);
        }
     }

   return(rates_total);
  }

//+------------------------------------------------------------------+
//| Helper: Calculate WMA on price array                             |
//+------------------------------------------------------------------+
double GetWMA(int index, int period, const double &series[])
  {
   double sum = 0.0;
   double weightSum = 0.0;

   for(int k = 0; k < period; k++)
     {
      int dataIndex = index - k;
      if(dataIndex < 0) break; 
      
      double weight = period - k;
      sum += series[dataIndex] * weight;
      weightSum += weight;
     }

   return (weightSum != 0) ? (sum / weightSum) : 0;
  }

//+------------------------------------------------------------------+
//| Helper: Calculate WMA on a buffer array                          |
//+------------------------------------------------------------------+
double GetWMA_OnBuffer(int index, int period, const double &buffer[])
  {
   double sum = 0.0;
   double weightSum = 0.0;

   for(int k = 0; k < period; k++)
     {
      int dataIndex = index - k;
      // Safety check not strictly needed if main loop logic is correct, but good practice
      if(dataIndex < 0) break; 

      double weight = period - k;
      sum += buffer[dataIndex] * weight;
      weightSum += weight;
     }

   return (weightSum != 0) ? (sum / weightSum) : 0;
  }
//+------------------------------------------------------------------+