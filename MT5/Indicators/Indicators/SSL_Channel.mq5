//+------------------------------------------------------------------+
//|                                                  SSL_Channel.mq5 |
//|                                      NNFX SSL Channel Indicator  |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "1.00"
#property description "SSL Channel (Gann High/Low Activator)"
#property indicator_chart_window
#property indicator_buffers 3
#property indicator_plots   2

//--- Plot settings
#property indicator_label1  "SSL Up"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrGreen
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

#property indicator_label2  "SSL Down"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Inputs
input int InpPeriod = 10; // Period

//--- Buffers
double SSLUpBuffer[];
double SSLDownBuffer[];
double HLVBuffer[]; // Internal State

//--- Handles
int hHighMA;
int hLowMA;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   SetIndexBuffer(0, SSLUpBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, SSLDownBuffer, INDICATOR_DATA);
   SetIndexBuffer(2, HLVBuffer, INDICATOR_CALCULATIONS);
   
   PlotIndexSetString(0, PLOT_LABEL, "SSL Up");
   PlotIndexSetString(1, PLOT_LABEL, "SSL Down");
   
   // SSL uses SMA of Highs and Lows
   hHighMA = iMA(_Symbol, _Period, InpPeriod, 0, MODE_SMA, PRICE_HIGH);
   hLowMA  = iMA(_Symbol, _Period, InpPeriod, 0, MODE_SMA, PRICE_LOW);
   
   if(hHighMA == INVALID_HANDLE || hLowMA == INVALID_HANDLE)
      return(INIT_FAILED);
      
   IndicatorSetString(INDICATOR_SHORTNAME, "SSL Channel(" + IntegerToString(InpPeriod) + ")");
   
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
   if(rates_total < InpPeriod) return(0);

   int start = prev_calculated - 1;
   if(start < 1) start = 1;

   // Get MA Data
   double maHigh[], maLow[];
   if(CopyBuffer(hHighMA, 0, 0, rates_total, maHigh) <= 0) return(0);
   if(CopyBuffer(hLowMA, 0, 0, rates_total, maLow) <= 0) return(0);

   for(int i = start; i < rates_total; i++)
   {
      double hlv = HLVBuffer[i-1]; // Default to previous trend
      
      // Trend Switch Logic
      if(close[i] > maHigh[i]) 
         hlv = 1;
      else if(close[i] < maLow[i]) 
         hlv = -1;
         
      HLVBuffer[i] = hlv;

      // Assign Lines based on Trend
      if(hlv < 0)
      {
         SSLUpBuffer[i]   = maLow[i];  // Resistance (Red)
         SSLDownBuffer[i] = maHigh[i]; // Support (Green) - Wait, logic inversion below
      }
      else
      {
         SSLUpBuffer[i]   = maHigh[i]; // Support (Green)
         SSLDownBuffer[i] = maLow[i];  // Resistance (Red)
      }
      // Note: Typically SSL Up is Green (Bullish Support) and Down is Red (Bearish Resistance)
      // We map Buffer 0 to Green and Buffer 1 to Red.
      // If Bullish (hlv=1): We are above HighMA. Green Line follows LowMA? 
      // Standard SSL: 
      // If Close > HighMA -> Bullish. Green line is LowMA (Stop), Red is HighMA.
      
      if (hlv == 1) {
          SSLUpBuffer[i] = maLow[i];   // Green Line (Support)
          SSLDownBuffer[i] = maHigh[i]; // Red Line (Resistance)
      } else {
          SSLUpBuffer[i] = maHigh[i];  // Green Line (Resistance/Swapped)
          SSLDownBuffer[i] = maLow[i]; // Red Line (Support/Swapped)
      }
   }
   return(rates_total);
}
//+------------------------------------------------------------------+