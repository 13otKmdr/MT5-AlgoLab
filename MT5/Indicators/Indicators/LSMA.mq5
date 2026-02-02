//+------------------------------------------------------------------+
//|                                                         LSMA.mq5 |
//|                                  Copyright 2025, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Example"
#property link      "https://www.mql5.com"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1

//--- Plot LSMA
#property indicator_label1  "LSMA"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrRed
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Input Parameters
input int      InpPeriod = 21;         // Period
input ENUM_APPLIED_PRICE InpPrice = PRICE_CLOSE; // Applied Price

//--- Indicator Buffers
double         LSMABuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
//--- Set indicator buffers
   SetIndexBuffer(0, LSMABuffer, INDICATOR_DATA);
   
//--- Set plot label
   PlotIndexSetString(0, PLOT_LABEL, "LSMA(" + IntegerToString(InpPeriod) + ")");
   
//--- Set precision
   IndicatorSetInteger(INDICATOR_DIGITS, _Digits);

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
      //--- Variables for Regression Calculation
      double sum_x = 0;      // Sum of X (Time/Index)
      double sum_y = 0;      // Sum of Y (Price)
      double sum_xy = 0;     // Sum of X * Y
      double sum_xx = 0;     // Sum of X^2

      //--- Linear Regression Loop
      // We iterate backwards from the current bar 'i' for 'InpPeriod' bars
      for(int k = 0; k < InpPeriod; k++)
        {
         // 'x' is the position in the window (0 to Period-1)
         // We use k as x for simplicity. 
         // Recent data (i) is x = InpPeriod-1, oldest is x = 0
         
         double val = price[i - (InpPeriod - 1) + k];
         double x = k + 1; // 1-based index usually works cleaner for regression weights
         
         sum_x += x;
         sum_y += val;
         sum_xy += x * val;
         sum_xx += x * x;
        }

      //--- Calculate Slope (m) and Intercept (b)
      // Formula: y = mx + b
      // m = (N * SumXY - SumX * SumY) / (N * SumXX - SumX * SumX)
      // b = (SumY - m * SumX) / N
      
      double N = (double)InpPeriod;
      double m = (N * sum_xy - sum_x * sum_y) / (N * sum_xx - sum_x * sum_x);
      double b = (sum_y - m * sum_x) / N;

      //--- Calculate LSMA Value
      // The LSMA value is the regression line value at the CURRENT bar.
      // Since our loop 'x' went from 1 to Period (where Period is the current bar),
      // we solve y = mx + b for x = Period.
      
      LSMABuffer[i] = m * N + b;
     }

   return(rates_total);
  }
//+------------------------------------------------------------------+