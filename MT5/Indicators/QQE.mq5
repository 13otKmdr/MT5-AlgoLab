//+------------------------------------------------------------------+
//|                                                          QQE.mq5 |
//|                       Quantitative Qualitative Estimation (NNFX) |
//+------------------------------------------------------------------+
#property copyright "NNFX Strategy Builder"
#property version   "3.00"
#property description "Quantitative Qualitative Estimation - NNFX spec"
#property indicator_separate_window
#property indicator_buffers 14
#property indicator_plots   4

//--- Plot 1: RSI MA (Fast Line)
#property indicator_label1  "RSI MA"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Plot 2: FastAtrRsiTL
#property indicator_label2  "FastAtrRsiTL"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrOrange
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Plot 3: Upper Band
#property indicator_label3  "Upper"
#property indicator_type3   DRAW_LINE
#property indicator_color3  clrSlateGray
#property indicator_style3  STYLE_DOT
#property indicator_width3  1

#property indicator_label4  "Lower"
#property indicator_type4   DRAW_LINE
#property indicator_color4  clrSlateGray
#property indicator_style4  STYLE_DOT
#property indicator_width4  1

//--- Inputs
input int    RSI_Period = 6;                 // RSI Length
input int    SF = 5;                         // RSI smoothing
input double QQE_Factor = 4.236;             // Fast QQE Factor
input int    ThreshHold = 3;                 // Hold bars on RSI 50 line
input ENUM_APPLIED_PRICE src2 = PRICE_CLOSE; // RSI Source
input int    length = 50;                    // Bollinger Length
input double mult2 = 0.35;                   // BB Multiplier

//--- Plotted buffers
double RsiMaBuffer[];
double FastAtrRsiTLBuffer[];
double UpperBandBuffer[];
double LowerBandBuffer[];

//--- Hidden buffers
double LongSignalBuffer[];
double ShortSignalBuffer[];
double AtrRsiBuffer[];
double MaAtrRsiBuffer[];
double MaMaAtrBuffer[];
double LongBandBuffer[];
double ShortBandBuffer[];
double CenteredFastBuffer[];
double AboveCountBuffer[];
double BelowCountBuffer[];

//--- Handles
int HandleRSI = INVALID_HANDLE;

//+------------------------------------------------------------------+
//| Initialization                                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
   if(RSI_Period < 2)
     {
      Print("QQE: RSI_Period must be >= 2");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(SF < 1)
     {
      Print("QQE: SF must be >= 1");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(length < 1)
     {
      Print("QQE: length must be >= 1");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(mult2 <= 0.0)
     {
      Print("QQE: mult2 must be > 0");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(ThreshHold < 0)
     {
      Print("QQE: ThreshHold must be >= 0");
      return(INIT_PARAMETERS_INCORRECT);
     }

   SetIndexBuffer(0, RsiMaBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, FastAtrRsiTLBuffer, INDICATOR_DATA);
   SetIndexBuffer(2, UpperBandBuffer, INDICATOR_DATA);
   SetIndexBuffer(3, LowerBandBuffer, INDICATOR_DATA);
   SetIndexBuffer(4, LongSignalBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(5, ShortSignalBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(6, AtrRsiBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(7, MaAtrRsiBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(8, MaMaAtrBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(9, LongBandBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(10, ShortBandBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(11, CenteredFastBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(12, AboveCountBuffer, INDICATOR_CALCULATIONS);
   SetIndexBuffer(13, BelowCountBuffer, INDICATOR_CALCULATIONS);

   const int wilders_period = RSI_Period * 2 - 1;
   const int draw_begin = MathMax(MathMax(SF, wilders_period), length);
   for(int i = 0; i < 4; ++i)
     {
      PlotIndexSetInteger(i, PLOT_DRAW_BEGIN, draw_begin);
      PlotIndexSetDouble(i, PLOT_EMPTY_VALUE, EMPTY_VALUE);
     }

   HandleRSI = iRSI(_Symbol, _Period, RSI_Period, src2);
   if(HandleRSI == INVALID_HANDLE)
     {
      Print("QQE: Failed to create RSI handle");
      return(INIT_FAILED);
     }

   string name = StringFormat("QQE(%d,%d,%.3f)", RSI_Period, SF, QQE_Factor);
   IndicatorSetString(INDICATOR_SHORTNAME, name);
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Deinitialization                                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   if(HandleRSI != INVALID_HANDLE)
     {
      IndicatorRelease(HandleRSI);
      HandleRSI = INVALID_HANDLE;
     }
  }

//+------------------------------------------------------------------+
double GetAlpha(const int period)
  {
   return(2.0 / (period + 1.0));
  }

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
   const int wilders_period = RSI_Period * 2 - 1;
   const int min_bars = MathMax(MathMax(SF, wilders_period), length);
   if(rates_total <= min_bars)
      return(0);

   static double rsi_raw[];
   ArrayResize(rsi_raw, rates_total);
   if(CopyBuffer(HandleRSI, 0, 0, rates_total, rsi_raw) <= 0)
      return(prev_calculated);

   const double alpha_sf = GetAlpha(SF);
   const double alpha_w = GetAlpha(wilders_period);

   int start = prev_calculated - 1;
   if(start < min_bars)
      start = min_bars;

   for(int i = start; i < rates_total; ++i)
     {
      const double rsi_val = rsi_raw[i];
      if(rsi_val == EMPTY_VALUE || !MathIsValidNumber(rsi_val))
        {
         RsiMaBuffer[i] = EMPTY_VALUE;
         FastAtrRsiTLBuffer[i] = EMPTY_VALUE;
         UpperBandBuffer[i] = EMPTY_VALUE;
         LowerBandBuffer[i] = EMPTY_VALUE;
         continue;
        }

      double prev_rsi_ma = (i > 0 && RsiMaBuffer[i - 1] != EMPTY_VALUE) ? RsiMaBuffer[i - 1] : rsi_val;
      RsiMaBuffer[i] = prev_rsi_ma + alpha_sf * (rsi_val - prev_rsi_ma);

      double prev_rsi = (i > 0 && RsiMaBuffer[i - 1] != EMPTY_VALUE) ? RsiMaBuffer[i - 1] : RsiMaBuffer[i];
      double atr_rsi = MathAbs(RsiMaBuffer[i] - prev_rsi);
      AtrRsiBuffer[i] = atr_rsi;

      double prev_ma_atr = (i > 0 && MaAtrRsiBuffer[i - 1] != EMPTY_VALUE) ? MaAtrRsiBuffer[i - 1] : atr_rsi;
      MaAtrRsiBuffer[i] = prev_ma_atr + alpha_w * (atr_rsi - prev_ma_atr);

      double prev_mama = (i > 0 && MaMaAtrBuffer[i - 1] != EMPTY_VALUE) ? MaMaAtrBuffer[i - 1] : MaAtrRsiBuffer[i];
      MaMaAtrBuffer[i] = prev_mama + alpha_w * (MaAtrRsiBuffer[i] - prev_mama);
      double dar = MaMaAtrBuffer[i] * QQE_Factor;

      double prev_long = (i > 0 && LongBandBuffer[i - 1] != EMPTY_VALUE) ? LongBandBuffer[i - 1] : (RsiMaBuffer[i] - dar);
      double prev_short = (i > 0 && ShortBandBuffer[i - 1] != EMPTY_VALUE) ? ShortBandBuffer[i - 1] : (RsiMaBuffer[i] + dar);
      double prev_rsi_val = (i > 0 && RsiMaBuffer[i - 1] != EMPTY_VALUE) ? RsiMaBuffer[i - 1] : RsiMaBuffer[i];

      double new_long = RsiMaBuffer[i] - dar;
      double new_short = RsiMaBuffer[i] + dar;

      if(prev_rsi_val > prev_long && RsiMaBuffer[i] > prev_long)
         new_long = MathMax(prev_long, new_long);
      if(prev_rsi_val < prev_short && RsiMaBuffer[i] < prev_short)
         new_short = MathMin(prev_short, new_short);

      LongBandBuffer[i] = new_long;
      ShortBandBuffer[i] = new_short;

      int prev_trend = (i > 0 && FastAtrRsiTLBuffer[i - 1] != EMPTY_VALUE && LongBandBuffer[i - 1] != EMPTY_VALUE) ?
                       (FastAtrRsiTLBuffer[i - 1] >= LongBandBuffer[i - 1] ? 1 : -1) : 1;

      bool cross_up = (prev_short != EMPTY_VALUE && prev_rsi_val < prev_short && RsiMaBuffer[i] > prev_short);
      bool cross_down = (prev_long != EMPTY_VALUE && prev_rsi_val > prev_long && RsiMaBuffer[i] < prev_long);
      int trend = prev_trend;
      if(cross_up)
         trend = 1;
      else if(cross_down)
         trend = -1;

      FastAtrRsiTLBuffer[i] = (trend == 1 ? LongBandBuffer[i] : ShortBandBuffer[i]);

      CenteredFastBuffer[i] = FastAtrRsiTLBuffer[i] - 50.0;

      double upper = EMPTY_VALUE;
      double lower = EMPTY_VALUE;
      if(i >= length - 1)
        {
         double sum = 0.0;
         bool ready = true;
         for(int j = 0; j < length; ++j)
           {
            const int idx = i - j;
            if(idx < 0)
              {
               ready = false;
               break;
              }
            double val = CenteredFastBuffer[idx];
            if(val == EMPTY_VALUE)
              {
               ready = false;
               break;
              }
            sum += val;
           }
         if(ready)
           {
            double mean = sum / length;
            double variance = 0.0;
            for(int j = 0; j < length; ++j)
              {
               const int idx = i - j;
               double val = CenteredFastBuffer[idx];
               variance += MathPow(val - mean, 2);
              }
            variance /= length;
            double std_dev = MathSqrt(variance);
            upper = mean + mult2 * std_dev;
            lower = mean - mult2 * std_dev;
           }
        }
      UpperBandBuffer[i] = upper;
      LowerBandBuffer[i] = lower;

      double prev_above = (i > 0 && AboveCountBuffer[i - 1] != EMPTY_VALUE) ? AboveCountBuffer[i - 1] : 0.0;
      double prev_below = (i > 0 && BelowCountBuffer[i - 1] != EMPTY_VALUE) ? BelowCountBuffer[i - 1] : 0.0;
      AboveCountBuffer[i] = (RsiMaBuffer[i] >= 50.0 ? prev_above + 1.0 : 0.0);
      BelowCountBuffer[i] = (RsiMaBuffer[i] < 50.0 ? prev_below + 1.0 : 0.0);

      double centered_rsi = RsiMaBuffer[i] - 50.0;
      bool long_condition = (upper != EMPTY_VALUE && centered_rsi > upper && AboveCountBuffer[i] >= ThreshHold);
      bool short_condition = (lower != EMPTY_VALUE && centered_rsi < lower && BelowCountBuffer[i] >= ThreshHold);
      LongSignalBuffer[i] = long_condition ? 1.0 : 0.0;
      ShortSignalBuffer[i] = short_condition ? 1.0 : 0.0;
     }

   return(rates_total);
  }
//+------------------------------------------------------------------+
