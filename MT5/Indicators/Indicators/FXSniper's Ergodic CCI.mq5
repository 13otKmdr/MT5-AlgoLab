//+------------------------------------------------------------------+
//|                               FX_Snipers_Ergodic_CCI_Trigger.mq5 |
//|                      Translated from MQL4 to MQL5                |
//|                      Original Copyright © 2004, Fx Sniper        |
//+------------------------------------------------------------------+
#property copyright "Copyright © 2004, Fx Sniper / Translated to MQL5"
#property link      "http://www.dunno.net/"
#property version   "1.10"
#property description "FX Sniper's Ergodic CCI & Trigger"

//---- indicator settings
#property indicator_separate_window
#property indicator_buffers 8 
#property indicator_plots   2

//---- Plot settings
#property indicator_label1  "Ergodic CCI"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

#property indicator_label2  "Trigger Line"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_style2  STYLE_SOLID
#property indicator_width2  1

//---- Inputs (to match Settings.mqh)
input int period_q      = 2;    // Q smoothing period
input int period_r      = 10;   // R smoothing period
input int period_s      = 5;    // S smoothing period
input int signal_period = 3;    // Signal Period

//---- Indicator Buffers
double ErgoCCIBuffer[]; // Buffer 0
double TriggerBuffer[]; // Buffer 1 (Signal)
double mtmBuffer[];     // Buffer 2
double var1Buffer[];    // Buffer 3
double var2Buffer[];    // Buffer 4
double absmtmBuffer[];  // Buffer 5
double var2aBuffer[];   // Buffer 6
double var2bBuffer[];   // Buffer 7

//---- Extra arrays for intermediate calculations
double SmoothVar2[];
double SmoothVar2b[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //---- buffer mapping
   SetIndexBuffer(0, ErgoCCIBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, TriggerBuffer, INDICATOR_DATA);
   SetIndexBuffer(2, mtmBuffer,     INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, var1Buffer,    INDICATOR_CALCULATIONS);
   SetIndexBuffer(4, var2Buffer,    INDICATOR_CALCULATIONS);
   SetIndexBuffer(5, absmtmBuffer,  INDICATOR_CALCULATIONS);
   SetIndexBuffer(6, var2aBuffer,   INDICATOR_CALCULATIONS);
   SetIndexBuffer(7, var2bBuffer,   INDICATOR_CALCULATIONS);

   //---- set arrays as series to match MQL4 indexing (0 = current)
   ArraySetAsSeries(ErgoCCIBuffer, true);
   ArraySetAsSeries(TriggerBuffer, true);
   ArraySetAsSeries(mtmBuffer, true);
   ArraySetAsSeries(var1Buffer, true);
   ArraySetAsSeries(var2Buffer, true);
   ArraySetAsSeries(absmtmBuffer, true);
   ArraySetAsSeries(var2aBuffer, true);
   ArraySetAsSeries(var2bBuffer, true);

   //---- naming
   IndicatorSetString(INDICATOR_SHORTNAME, StringFormat("ErgodicCCI(%d,%d,%d,%d)", period_q, period_r, period_s, signal_period));
   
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
   if(rates_total < period_r + period_q + period_s + signal_period) return(0);

   if(ArraySize(SmoothVar2) != rates_total) {
      ArrayResize(SmoothVar2, rates_total); ArraySetAsSeries(SmoothVar2, true);
      ArrayResize(SmoothVar2b, rates_total); ArraySetAsSeries(SmoothVar2b, true);
   }

   ArraySetAsSeries(close, true);

   int limit = rates_total - prev_calculated;
   if(limit > 1) limit = rates_total - 2;
   if(limit < 0) limit = 0;

   // 1. Momentum and Absolute Momentum
   for(int i = limit; i >= 0; i--)
   {
      mtmBuffer[i] = close[i] - close[i + 1];
      absmtmBuffer[i] = MathAbs(mtmBuffer[i]);
   }

   // 2. EMA calculations (cascaded)
   CalculateEMA(mtmBuffer,    var1Buffer,  period_q, rates_total, limit, prev_calculated);
   CalculateEMA(var1Buffer,   var2Buffer,  period_r, rates_total, limit, prev_calculated);
   CalculateEMA(absmtmBuffer, var2aBuffer, period_q, rates_total, limit, prev_calculated);
   CalculateEMA(var2aBuffer,  var2bBuffer, period_r, rates_total, limit, prev_calculated);
   
   // 3. Intermediate Smoothing
   CalculateEMA(var2Buffer,  SmoothVar2,  period_s, rates_total, limit, prev_calculated);
   CalculateEMA(var2bBuffer, SmoothVar2b, period_s, rates_total, limit, prev_calculated);

   // 4. Ergodic CCI
   for(int i = limit; i >= 0; i--)
   {
      double denom = SmoothVar2b[i];
      if(denom != 0)
         ErgoCCIBuffer[i] = (500 * SmoothVar2[i]) / denom;
      else
         ErgoCCIBuffer[i] = 0;
   }

   // 5. Trigger Line
   CalculateEMA(ErgoCCIBuffer, TriggerBuffer, signal_period, rates_total, limit, prev_calculated);

   return(rates_total);
}

//+------------------------------------------------------------------+
//| Helper: Calculate EMA on Array                                   |
//+------------------------------------------------------------------+
void CalculateEMA(const double &src[], double &dst[], int period, int rates_total, int limit, int prev_calculated)
{
   if(period <= 0) return;
   double k = 2.0 / (period + 1.0);
   
   int start = limit;
   if(start >= rates_total - 1) start = rates_total - 2;

   // Initialize first value if doing a full calculation
   if (prev_calculated == 0)
   {
       int first_bar = rates_total - period;
       double sum = 0;
       for(int i=rates_total-1; i>=first_bar; i--) sum += src[i];
       dst[first_bar] = sum/period;
       start = first_bar - 1;
   }
   
   for(int i = start; i >= 0; i--)
   {
      double prev_val = dst[i+1];
      dst[i] = src[i] * k + prev_val * (1.0 - k);
   }
}
//+------------------------------------------------------------------+
