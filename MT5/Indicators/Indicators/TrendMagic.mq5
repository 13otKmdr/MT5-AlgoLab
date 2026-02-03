//+------------------------------------------------------------------+
//|                                                   TrendMagic.mq5 |
//|                                  Copyright 2025, User Request AI |
//|                                       Based on KivancOzbilgic TM |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025"
#property link      ""
#property version   "1.10"
#property indicator_chart_window
#property indicator_buffers 4
#property indicator_plots   1

//--- Plot MagicTrend
#property indicator_label1  "Trend Magic"
#property indicator_type1   DRAW_COLOR_LINE
#property indicator_color1  clrBlue,clrRed
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Inputs (to match Settings.mqh)
input int    tm_period = 20;    // CCI period
input double tm_coeff  = 1.0;   // ATR Multiplier
input int    tm_AP     = 5;     // ATR Period
input ENUM_APPLIED_PRICE tm_src = PRICE_CLOSE; // Source

//--- Indicator Buffers
double         TrendBuffer[];
double         ColorBuffer[];
double         CCIBuffer[]; // Intermediate buffer for CCI values
double         ATRBuffer[]; // Intermediate buffer for ATR values

//--- Handles
int            hCCI;
int            hATR;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- binding buffers
   SetIndexBuffer(0, TrendBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, ColorBuffer, INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2, CCIBuffer,   INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, ATRBuffer,   INDICATOR_CALCULATIONS);

   //--- set plot names
   PlotIndexSetString(0, PLOT_LABEL, "Trend Magic");
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);

   //--- initialize handles
   hCCI = iCCI(_Symbol, _Period, tm_period, tm_src);
   if(hCCI == INVALID_HANDLE)
   {
      Print("Failed to create CCI handle");
      return(INIT_FAILED);
   }

   hATR = iATR(_Symbol, _Period, tm_AP);
   if(hATR == INVALID_HANDLE)
   {
      Print("Failed to create ATR handle");
      return(INIT_FAILED);
   }
   
   IndicatorSetString(INDICATOR_SHORTNAME, StringFormat("TrendMagic(%d, %d, %.1f)", tm_period, tm_AP, tm_coeff));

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
   //--- Check for sufficient data
   if(rates_total < tm_period || rates_total < tm_AP)
      return(0);

   //--- Copy data from handles
   int copied_cci = CopyBuffer(hCCI, 0, 0, rates_total, CCIBuffer);
   if(copied_cci < rates_total) return 0;
   
   int copied_atr = CopyBuffer(hATR, 0, 0, rates_total, ATRBuffer);
   if(copied_atr < rates_total) return 0;

   //--- Determine calculation start point
   int start = prev_calculated > 0 ? prev_calculated - 1 : 1;
   
   if (prev_calculated == 0)
   {
      TrendBuffer[0] = 0; // Initialize first bar
   }

   //--- Main Calculation Loop
   for(int i = start; i < rates_total; i++)
   {
      double cci = CCIBuffer[i];
      double atr = ATRBuffer[i];
      
      // Calculate UpT and DownT
      double upT = low[i] - (atr * tm_coeff);
      double downT = high[i] + (atr * tm_coeff);
      
      double prevMagic = TrendBuffer[i-1];
      double prevCCI = CCIBuffer[i-1];
      
      // Logic from Pine Script: MagicTrend := cci >= 0 ? (upT < nz(MagicTrend[1]) ? nz(MagicTrend[1]) : upT) : (downT > nz(MagicTrend[1]) ? nz(MagicTrend[1]) : downT)
      if(cci >= 0)
      {
         TrendBuffer[i] = (upT < prevMagic) ? prevMagic : upT;
      }
      else
      {
         TrendBuffer[i] = (downT > prevMagic) ? prevMagic : downT;
      }
      
      //--- Set Color
      if(cci >= 0)
      {
         ColorBuffer[i] = 0.0; // Blue
      }
      else
      {
         ColorBuffer[i] = 1.0; // Red
      }
   }

   return(rates_total);
}
//+------------------------------------------------------------------+
