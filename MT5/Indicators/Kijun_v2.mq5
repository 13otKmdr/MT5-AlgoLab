//+------------------------------------------------------------------+
//|                                                     Kijun_v2.mq5 |
//|                                      NNFX Baseline / Exit Logic  |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "1.00"
#property description "Kijun-Sen v2 (Average of Kijun and Modified Tenkan)"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "Kijun v2"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Inputs
input int    InpLength = 26;   // Length
input double InpKiDiv  = 1.0;  // Kijun Modifier (Divisor)
// Dummy input to accept the 3rd parameter passed by Indicators.mqh (SSL3Type)
input ENUM_APPLIED_PRICE InpPrice = PRICE_CLOSE; 

//--- Buffers
double BufferKijun[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0, BufferKijun, INDICATOR_DATA);
   PlotIndexSetString(0, PLOT_LABEL, "Kijun v2(" + IntegerToString(InpLength) + ")");
   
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
   // Check for sufficient data
   if(rates_total < InpLength) return(0);

   // Determine start index
   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   // Calculate Secondary Period (Length / Divisor)
   int lenMod = (int)MathRound(InpLength / (InpKiDiv > 0 ? InpKiDiv : 1));
   if(lenMod < 1) lenMod = 1;

   // Main Loop
   for(int i = start; i < rates_total; i++)
   {
      // 1. Calculate Standard Kijun (Base Length)
      // Look back 'InpLength' bars. 
      // We must ensure we don't look past the start of history.
      int startK = MathMax(0, i - InpLength + 1);
      
      // Get Highest High and Lowest Low for Base Length
      double highK = high[ArrayMaximum(high, startK, InpLength)];
      double lowK  = low[ArrayMinimum(low, startK, InpLength)];
      double kijunBase = (highK + lowK) / 2.0;

      // 2. Calculate Modified Tenkan (Modified Length)
      int startT = MathMax(0, i - lenMod + 1);
      
      // Get Highest High and Lowest Low for Modified Length
      double highT = high[ArrayMaximum(high, startT, lenMod)];
      double lowT  = low[ArrayMinimum(low, startT, lenMod)];
      double tenkanMod = (highT + lowT) / 2.0;

      // 3. Average them
      BufferKijun[i] = (kijunBase + tenkanMod) / 2.0;
   }

   return(rates_total);
}
//+------------------------------------------------------------------+