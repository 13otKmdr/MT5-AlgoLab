//+------------------------------------------------------------------+
//|                                                  Accelerator.mq5 |
//|                                  NNFX Adjustable Accelerator Osc |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "1.00"
#property description "Accelerator Oscillator with adjustable parameters"
#property indicator_separate_window
#property indicator_buffers 4
#property indicator_plots   1

//--- Plot settings
#property indicator_label1  "AC"
#property indicator_type1   DRAW_COLOR_HISTOGRAM
#property indicator_color1  clrGreen, clrRed
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Inputs
input int InpFastPeriod = 5;   // Fast SMA Period (Default 5)
input int InpSlowPeriod = 34;  // Slow SMA Period (Default 34)
input int InpSmoothPeriod = 5; // Smoothing Period (Default 5)

//--- Buffers
double ACBuffer[];
double ColorBuffer[];
double AOBuffer[];    // Intermediate AO calc
double SMA_AOBuffer[];// Intermediate SMA of AO

//--- Handles
int hFastMA;
int hSlowMA;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Indicator Buffers
   SetIndexBuffer(0, ACBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, ColorBuffer, INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2, AOBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, SMA_AOBuffer, INDICATOR_CALCULATIONS);

   //--- Plot Labels
   PlotIndexSetString(0, PLOT_LABEL, "AC(" + IntegerToString(InpFastPeriod) + "," + IntegerToString(InpSlowPeriod) + ")");
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);

   //--- Create MA Handles (AO is based on Median Price)
   hFastMA = iMA(_Symbol, _Period, InpFastPeriod, 0, MODE_SMA, PRICE_MEDIAN);
   hSlowMA = iMA(_Symbol, _Period, InpSlowPeriod, 0, MODE_SMA, PRICE_MEDIAN);

   if(hFastMA == INVALID_HANDLE || hSlowMA == INVALID_HANDLE)
   {
      Print("Failed to create MA handles for Accelerator");
      return(INIT_FAILED);
   }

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
   if(rates_total < InpSlowPeriod + InpSmoothPeriod)
      return(0);

   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   //--- Get MA Values
   double fast[], slow[];
   if(CopyBuffer(hFastMA, 0, 0, rates_total, fast) <= 0) return(0);
   if(CopyBuffer(hSlowMA, 0, 0, rates_total, slow) <= 0) return(0);

   //--- Calculate AO (Fast - Slow)
   for(int i = start; i < rates_total; i++)
   {
      AOBuffer[i] = fast[i] - slow[i];
   }

   //--- Calculate SMA of AO (Signal Line) manually
   // We need simple SMA of the AOBuffer with period InpSmoothPeriod
   for(int i = start; i < rates_total; i++)
   {
      if(i < InpSmoothPeriod - 1) 
      {
         SMA_AOBuffer[i] = 0.0;
         ACBuffer[i] = 0.0;
         continue;
      }

      double sum = 0.0;
      for(int k = 0; k < InpSmoothPeriod; k++)
      {
         sum += AOBuffer[i - k];
      }
      SMA_AOBuffer[i] = sum / InpSmoothPeriod;

      //--- Final AC Calculation: AC = AO - SMA(AO)
      ACBuffer[i] = AOBuffer[i] - SMA_AOBuffer[i];

      //--- Color Logic (Up = Green, Down = Red)
      if(i > 0)
      {
         if(ACBuffer[i] > ACBuffer[i-1])
            ColorBuffer[i] = 0; // Green
         else
            ColorBuffer[i] = 1; // Red
      }
   }

   return(rates_total);
}
//+------------------------------------------------------------------+