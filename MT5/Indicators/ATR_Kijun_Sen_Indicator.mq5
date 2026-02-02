//+------------------------------------------------------------------+
//|                                     ATR_Kijun_Sen_Indicator.mq5 |
//|                          Copyright 2025, Jared King & Gemini CLI |
//|                                        https://gemini.google.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Jared King & Gemini CLI"
#property link      "https://gemini.google.com"
#property version   "1.00"
#property indicator_chart_window
#property indicator_buffers 1
#property indicator_plots   1

#property indicator_label1  "TS_AKS"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrRed
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

input int n_AKS = 26;      // Length
input int Atr_AKS=5;       // Atr Period
input int Hhv_AKS=10;      // HHV Period
input double Mult_AKS=2.5;    // Multiplier

double TSAKSBuffer[];
int    ATRHandle;

int OnInit()
{
    SetIndexBuffer(0, TSAKSBuffer, INDICATOR_DATA);
    PlotIndexSetString(0, PLOT_LABEL, "TS_AKS");
    IndicatorSetString(INDICATOR_SHORTNAME, "ATR_Kijun-Sen");
    
    ATRHandle = iATR(_Symbol, _Period, Atr_AKS);

    return(INIT_SUCCEEDED);
}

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
    int begin = prev_calculated > 0 ? prev_calculated - 1 : 0;
    
    double atr_buffer[];
    if (CopyBuffer(ATRHandle, 0, 0, rates_total, atr_buffer) < rates_total) return 0;
    
    for (int i = begin; i < rates_total; i++)
    {
        if (i < 16) {
            TSAKSBuffer[i] = close[i];
            continue;
        }

        double modified_high_values[];
        ArrayResize(modified_high_values, Hhv_AKS);
        for(int j=0; j<Hhv_AKS; j++)
        {
            if (i - j < 0) continue;
            modified_high_values[j] = high[i-j] - Mult_AKS * atr_buffer[i-j];
        }

        double highest_modified_high = modified_high_values[ArrayMaximum(modified_high_values)];

        if (close[i] > highest_modified_high && close[i] > close[i-1]) {
            TSAKSBuffer[i] = highest_modified_high;
        } else {
            TSAKSBuffer[i] = TSAKSBuffer[i-1];
        }
    }
    return(rates_total);
}
