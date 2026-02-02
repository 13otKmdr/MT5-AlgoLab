//+------------------------------------------------------------------+
//|                                           AbsoluteStrength.mq5 |
//|                                    Converted from Pine Script v4 |
//+------------------------------------------------------------------+
#property copyright "Converted by Gemini"
#property version   "2.10"
#property description "Absolute Strength Histogram v2 | jh"
#property indicator_separate_window
#property indicator_buffers 4
#property indicator_plots   2

//--- Plot "SmthBulls"
#property indicator_label1  "Bulls"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrGreen
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Plot "SmthBears"
#property indicator_label2  "Bears"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_style2  STYLE_SOLID
#property indicator_width2  2

//--- Enums to match Settings.mqh
enum ENUM_Mode
{
   MODE_RSI,
   MODE_STOCH,
   MODE_ADX
};

enum ENUM_MA_Type
{
   MA_ALMA,
   MA_EMA,
   MA_WMA,
   MA_SMA,
   MA_SMMA,
   MA_HMA
};

//--- Inputs to match Settings.mqh
input int                  Length = 9;         // Period of Evaluation
input int                  Smooth = 3;         // Period of Smoothing
input ENUM_APPLIED_PRICE   src_asi = PRICE_CLOSE; // Source
input ENUM_Mode            Mode = MODE_RSI;    // Indicator Method
input ENUM_MA_Type         ma_type = MA_WMA;   // MA Type
input double               alma_offset  = 0.85;      // ALMA Offset
input double               alma_sigma   = 6.0;       // ALMA Sigma


//--- Buffers
double SmthBullsBuffer[];
double SmthBearsBuffer[];

//--- Calculation Buffers (Intermediate)
double RawBulls[];
double RawBears[];
double AvgBulls[];
double AvgBears[];
double WMA_Temp[]; // Helper for HMA
double Price[];

//+------------------------------------------------------------------+
//| Custom Indicator Initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Indicator Buffers Mapping
   SetIndexBuffer(0, SmthBullsBuffer, INDICATOR_DATA);
   SetIndexBuffer(1, SmthBearsBuffer, INDICATOR_DATA);
   
   //--- Calculation Buffers
   SetIndexBuffer(2, RawBulls, INDICATOR_CALCULATIONS);
   SetIndexBuffer(3, RawBears, INDICATOR_CALCULATIONS);
   SetIndexBuffer(4, AvgBulls, INDICATOR_CALCULATIONS);
   SetIndexBuffer(5, AvgBears, INDICATOR_CALCULATIONS);
   SetIndexBuffer(6, WMA_Temp, INDICATOR_CALCULATIONS);
   SetIndexBuffer(7, Price, INDICATOR_CALCULATIONS);

   //--- Plot Labels
   PlotIndexSetString(0, PLOT_LABEL, "Bulls");
   PlotIndexSetString(1, PLOT_LABEL, "Bears");

   //--- Short Name
   string short_name = "AbsStrength(" + IntegerToString(Length) + ")";
   IndicatorSetString(INDICATOR_SHORTNAME, short_name);
   
   //--- Digits
   IndicatorSetInteger(INDICATOR_DIGITS, 4);

   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Custom Indicator Iteration function                              |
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
   if(rates_total < Length + Smooth) return 0;

   int start;
   if(prev_calculated == 0)
   {
       start = 1;
       ArrayInitialize(Price, 0.0);
       // Get price history
       for(int i=0; i<rates_total; i++)
       {
           Price[i] = GetPrice(i, rates_total, src_asi, open, high, low, close);
       }
   }
   else
   {
       start = prev_calculated - 1;
   }

   // --- QUANT FIX: PREVENT ARRAY OUT OF RANGE ---
   // The loop below accesses Price[i-1]. If start is 0, this crashes the EA.
   if(start < 1) start = 1;
   // ---------------------------------------------

   //--- 1. Calculate Raw Bulls and Bears components based on Mode
   for(int i = start; i < rates_total; i++)
   {
      double price1 = Price[i];
      double price2 = Price[i-1];
      
      double bulls = 0;
      double bears = 0;

      if(Mode == MODE_RSI)
      {
         double diff = price1 - price2;
         bulls = (diff > 0) ? diff : 0;
         bears = (diff < 0) ? -diff : 0;
      }
      else if(Mode == MODE_STOCH)
      {
         double lowest = price1;
         double highest = price1;
         
         int lookback = MathMax(0, i - Length + 1);
         for(int k = i; k >= lookback; k--)
         {
            if(Price[k] < lowest) lowest = Price[k];
            if(Price[k] > highest) highest = Price[k];
         }
         
         bulls = price1 - lowest;
         bears = highest - price1;
      }
      else if(Mode == MODE_ADX)
      {
         double diffH = high[i] - high[i-1];
         double diffL = low[i-1] - low[i];
         
         bulls = (diffH > 0) ? diffH : 0;
         bears = (diffL > 0) ? diffL : 0;
      }
      
      RawBulls[i] = bulls;
      RawBears[i] = bears;
   }

   //--- 2. Calculate First Pass MA (AvgBulls/AvgBears) using Length
   CalculateCustomMA(rates_total, prev_calculated, RawBulls, AvgBulls, Length, ma_type);
   CalculateCustomMA(rates_total, prev_calculated, RawBears, AvgBears, Length, ma_type);

   //--- 3. Calculate Second Pass MA (SmthBulls/SmthBears) using Smooth
   CalculateCustomMA(rates_total, prev_calculated, AvgBulls, SmthBullsBuffer, Smooth, ma_type);
   CalculateCustomMA(rates_total, prev_calculated, AvgBears, SmthBearsBuffer, Smooth, ma_type);

   return(rates_total);
}

//+------------------------------------------------------------------+
//| Get Price Helper                                                 |
//+------------------------------------------------------------------+
double GetPrice(int i, int rates_total, ENUM_APPLIED_PRICE type, const double &open[], const double &high[], const double &low[], const double &close[])
{
    if(i < 0 || i >= rates_total) return 0.0;
    switch(type)
    {
        case PRICE_CLOSE:    return close[i];
        case PRICE_OPEN:     return open[i];
        case PRICE_HIGH:     return high[i];
        case PRICE_LOW:      return low[i];
        case PRICE_MEDIAN:   return (high[i] + low[i]) / 2.0;
        case PRICE_TYPICAL:  return (high[i] + low[i] + close[i]) / 3.0;
        case PRICE_WEIGHTED: return (high[i] + low[i] + 2 * close[i]) / 4.0;
        default: return close[i];
    }
}

double SeedRecursiveValue(const double &src[], double &dst[], int idx, int len)
{
    if(len <= 0 || idx <= 0)
        return idx >= 0 ? src[idx] : 0.0;

    double prev = dst[idx - 1];
    if(prev == 0.0 || prev == EMPTY_VALUE)
    {
        int count = MathMin(len, idx + 1);
        double sum = 0.0;
        for(int k = 0; k < count; ++k)
            sum += src[idx - k];
        prev = sum / (count > 0 ? count : 1);
        dst[idx - 1] = prev;
    }
    return prev;
}

//+------------------------------------------------------------------+
//| Custom MA Calculation Helper                                     |
//+------------------------------------------------------------------+
void CalculateCustomMA(const int rates_total, const int prev_calculated, 
                       const double &src[], double &dst[], int len, ENUM_MA_Type type)
{
    if (len <= 0) return;
    int start = prev_calculated > 0 ? prev_calculated - 1 : len;
    
    for(int i = start; i < rates_total; i++)
    {
        double val = 0;
        switch(type)
        {
            case MA_SMA:
                for(int k=0; k<len; k++) val += src[i-k];
                val /= len;
                break;
            case MA_EMA:
            {
                double prev_val = SeedRecursiveValue(src, dst, i, len);
                double alpha = 2.0 / (len + 1.0);
                val = alpha * src[i] + (1.0 - alpha) * prev_val;
                break;
            }
            case MA_WMA:
            {
                double sum = 0;
                double weightSum = 0;
                for(int k=0; k<len; k++) {
                   double w = (len - k);
                   sum += src[i-k] * w;
                   weightSum += w;
                }
                if (weightSum > 0) val = sum / weightSum;
                break;
            }
            case MA_SMMA:
            {
                double prev_val = SeedRecursiveValue(src, dst, i, len);
                val = (prev_val * (len - 1) + src[i]) / len;
                break;
            }
            case MA_ALMA:
            {
                double m = floor(alma_offset * (len - 1));
                double s = len / alma_sigma;
                double norm = 0;
                double sum_alma = 0;
                for (int k = 0; k < len; k++) {
                   double w = MathExp(-1 * MathPow(k - m, 2) / (2 * MathPow(s, 2)));
                   sum_alma += src[i - (len - 1 - k)] * w;
                   norm += w;
                }
                if (norm > 0) val = sum_alma / norm;
                break;
            }
            case MA_HMA:
            {
                int half_len = len / 2 > 0 ? len / 2 : 1;
                int sqrt_len = (int)MathRound(MathSqrt(len)) > 0 ? (int)MathRound(MathSqrt(len)) : 1;

                // WMA(n/2) and WMA(n) on src
                double wma_half = 0, wma_full = 0;
                double div_half = 0, div_full = 0;
                for(int k=0; k<half_len; k++) { double w=half_len-k; wma_half+=src[i-k]*w; div_half+=w; }
                if (div_half > 0) wma_half /= div_half;
                for(int k=0; k<len; k++) { double w=len-k; wma_full+=src[i-k]*w; div_full+=w; }
                if (div_full > 0) wma_full /= div_full;
                
                WMA_Temp[i] = 2 * wma_half - wma_full;
                
                // WMA(sqrt(n)) on the result
                double wma_final = 0, div_final = 0;
                for(int k=0; k<sqrt_len; k++) { double w=sqrt_len-k; wma_final+=WMA_Temp[i-k]*w; div_final+=w; }
                if (div_final > 0) val = wma_final;
                break;
            }
        }
        dst[i] = val;
    }
}
//+------------------------------------------------------------------+
