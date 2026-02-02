//+------------------------------------------------------------------+
//|                                         Jurik Moving Average.mq5 |
//|                                       Based on code by Everget   |
//|                                  Converted for MT5 by Assistant  |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Assistant"
#property link      ""
#property version   "1.00"
#property description "Jurik Moving Average (JMA)"

//--- Indicator Settings
#property indicator_chart_window
#property indicator_buffers 5
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "JMA"
#property indicator_type1   DRAW_COLOR_LINE
#property indicator_color1  clrLime, clrRed, C'109,30,127' // Green, Red, Purple (#6d1e7f)
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Input Parameters
input int              InpLength = 7;          // Length
input int              InpPhase  = 50;         // Phase (-100 to 100)
input int              InpPower  = 2;          // Power
input bool             InpHighlight = true;    // Highlight Movements?
input ENUM_APPLIED_PRICE InpPrice = PRICE_CLOSE; // Source

//--- Indicator Buffers
double JMABuffer[];
double ColorBuffer[];
double e0Buffer[];
double e1Buffer[];
double e2Buffer[];

//--- Global variables for calculation
double phaseRatio;
double beta;
double alpha;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Indicator buffers mapping
   SetIndexBuffer(0, JMABuffer, INDICATOR_DATA);
   SetIndexBuffer(1, ColorBuffer, INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2, e0Buffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, e1Buffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(4, e2Buffer, INDICATOR_CALCULATIONS);

   //--- Plot label
   PlotIndexSetString(0, PLOT_LABEL, "JMA");

   //--- Pre-calculate constants (Optimization)
   // Phase Ratio Logic: phase < -100 ? 0.5 : phase > 100 ? 2.5 : phase / 100 + 1.5
   phaseRatio = (InpPhase < -100) ? 0.5 : (InpPhase > 100) ? 2.5 : (double)InpPhase / 100.0 + 1.5;

   // Beta Logic: 0.45 * (length - 1) / (0.45 * (length - 1) + 2)
   beta = 0.45 * (InpLength - 1) / (0.45 * (InpLength - 1) + 2.0);

   // Alpha Logic: pow(beta, power)
   alpha = MathPow(beta, InpPower);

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
   if(rates_total < 2)
      return(0);

   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   //--- Main Calculation Loop
   for(int i = start; i < rates_total; i++)
   {
      double src = price[i];
      
      // Initialize previous values
      // In Pine Script nz(x[1]) returns 0.0 if x[1] doesn't exist.
      // However, for moving averages, we initialize with price to avoid "fly-in" from zero.
      double prev_e0  = (i > 0) ? e0Buffer[i-1] : src;
      double prev_e1  = (i > 0) ? e1Buffer[i-1] : 0.0;
      double prev_e2  = (i > 0) ? e2Buffer[i-1] : 0.0;
      double prev_jma = (i > 0) ? JMABuffer[i-1] : src;

      // e0 calculation
      // e0 := (1 - alpha) * src + alpha * nz(e0[1])
      e0Buffer[i] = (1 - alpha) * src + alpha * prev_e0;

      // e1 calculation
      // e1 := (src - e0) * (1 - beta) + beta * nz(e1[1])
      e1Buffer[i] = (src - e0Buffer[i]) * (1 - beta) + beta * prev_e1;

      // e2 calculation
      // e2 := (e0 + phaseRatio * e1 - nz(jma[1])) * pow(1 - alpha, 2) + pow(alpha, 2) * nz(e2[1])
      double t1 = (e0Buffer[i] + phaseRatio * e1Buffer[i] - prev_jma);
      double t2 = MathPow(1 - alpha, 2);
      double t3 = MathPow(alpha, 2);
      
      e2Buffer[i] = t1 * t2 + t3 * prev_e2;

      // JMA calculation
      // jma := e2 + nz(jma[1])
      JMABuffer[i] = e2Buffer[i] + prev_jma;

      // Color Logic
      if(!InpHighlight)
      {
         ColorBuffer[i] = 2; // Index 2 is the Purple color
      }
      else
      {
         if(i > 0)
         {
            if(JMABuffer[i] > JMABuffer[i-1])
               ColorBuffer[i] = 0; // Index 0 is Green (Up)
            else if(JMABuffer[i] < JMABuffer[i-1])
               ColorBuffer[i] = 1; // Index 1 is Red (Down)
            else
               ColorBuffer[i] = ColorBuffer[i-1]; // Unchanged
         }
         else
         {
            ColorBuffer[i] = 0; // Default first bar
         }
      }
   }

   return(rates_total);
}
//+------------------------------------------------------------------+