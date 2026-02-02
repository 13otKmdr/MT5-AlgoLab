//+------------------------------------------------------------------+
//|                                           Damiani_Volatmeter.mq5 |
//|                                  Based on code by Ricardo Damiani|
//|                                     NNFX Implementation by Gemini|
//+------------------------------------------------------------------+
#property copyright "Ricardo Damiani / NNFX Version"
#property link      "https://www.mql5.com"
#property version   "1.00"
#property indicator_separate_window
#property indicator_buffers 3
#property indicator_plots   1

//--- Plot Settings
#property indicator_label1  "Damiani Volatmeter"
#property indicator_type1   DRAW_HISTOGRAM
#property indicator_color1  clrSilver
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Inputs (Matches NNFX_TV_Indicator.md)
input int      InpVisAtr      = 13;    // Viscosity ATR Period
input int      InpVisStd      = 20;    // Viscosity StdDev Period
input int      InpSedAtr      = 40;    // Sedimentation ATR Period
input int      InpSedStd      = 100;   // Sedimentation StdDev Period
input double   InpThreshold   = 1.4;   // Threshold Level
input bool     InpLagSupressor= true;  // Lag Suppressor

//--- Buffers
double         ValBuffer[];      // The output value (vol - t)
double         VolBuffer[];      // Internal: Holds 'vol' history for lag suppressor
double         ColorBuffer[];    // Dynamic color buffer (optional visual aid)

//--- Handles
int            hAtrVis, hAtrSed;
int            hStdVis, hStdSed;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
   //--- Mapping
   SetIndexBuffer(0, ValBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, VolBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(2, ColorBuffer, INDICATOR_COLOR_INDEX);

   //--- Indicator Handles
   hAtrVis = iATR(_Symbol, _Period, InpVisAtr);
   hAtrSed = iATR(_Symbol, _Period, InpSedAtr);
   hStdVis = iStdDev(_Symbol, _Period, InpVisStd, 0, MODE_SMA, PRICE_CLOSE);
   hStdSed = iStdDev(_Symbol, _Period, InpSedStd, 0, MODE_SMA, PRICE_CLOSE);

   if(hAtrVis == INVALID_HANDLE || hAtrSed == INVALID_HANDLE ||
      hStdVis == INVALID_HANDLE || hStdSed == INVALID_HANDLE)
     {
      Print("Damiani: Failed to create handles.");
      return(INIT_FAILED);
     }

   //--- Plot Props
   PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, 0.0);
   IndicatorSetString(INDICATOR_SHORTNAME, "Damiani Volatmeter");
   IndicatorSetInteger(INDICATOR_DIGITS, 4);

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
   // Check sufficient history
   int max_period = MathMax(MathMax(InpVisAtr, InpSedAtr), MathMax(InpVisStd, InpSedStd));
   if(rates_total < max_period + 3) return 0;

   //--- Define iteration range
   int start = prev_calculated - 1;
   if(start < 0) start = 0;

   //--- Helper Buffers
   double atrVis[], atrSed[], stdVis[], stdSed[];
   
   // Copy Data
   if(CopyBuffer(hAtrVis, 0, 0, rates_total, atrVis) <= 0) return 0;
   if(CopyBuffer(hAtrSed, 0, 0, rates_total, atrSed) <= 0) return 0;
   if(CopyBuffer(hStdVis, 0, 0, rates_total, stdVis) <= 0) return 0;
   if(CopyBuffer(hStdSed, 0, 0, rates_total, stdSed) <= 0) return 0;

   //--- Main Loop
   for(int i = start; i < rates_total; i++)
     {
      // 1. Calculate Volatility Component (ATR Ratio)
      double vol = 0.0;
      double denomAtr = atrSed[i];
      
      if(denomAtr != 0)
         vol = atrVis[i] / denomAtr;

      // 2. Apply Lag Suppressor (Pine Logic: s1=vol[1], s3=vol[3])
      if(InpLagSupressor)
        {
         double s1 = (i >= 1) ? VolBuffer[i-1] : vol;
         double s3 = (i >= 3) ? VolBuffer[i-3] : vol;
         // Formula: vol + 0.5 * (s1 - s3)
         vol = vol + 0.5 * (s1 - s3);
        }
      
      // Store calculated vol for future reference
      VolBuffer[i] = vol;

      // 3. Calculate Threshold Component (StdDev Ratio)
      double anti_thres = 0.0;
      double denomStd = stdSed[i];
      
      if(denomStd != 0)
         anti_thres = stdVis[i] / denomStd;

      // 4. Final Calculation
      double t = InpThreshold - anti_thres;
      
      // Result = Volatility - Threshold
      // If Result > 0, Volatility is high enough (Trade)
      // If Result < 0, Volatility is too low (Block)
      ValBuffer[i] = vol - t;
     }

   return(rates_total);
  }
//+------------------------------------------------------------------+