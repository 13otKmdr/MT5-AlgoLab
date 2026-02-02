//+------------------------------------------------------------------+
//|                                                   CustomATR.mq5 |
//|                          Copyright 2025, Jared King & Gemini CLI |
//|                                        https://gemini.google.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Jared King & Gemini CLI"
#property link      "https://gemini.google.com"
#property version   "1.00"
#property indicator_chart_window

#include <MovingAverages.mqh>

#property indicator_buffers 2
#property indicator_plots   1
#property indicator_label1  "CustomATR"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  1

//--- input parameters
input int InpAtrPeriod = 10;
input ENUM_MA_METHOD InpSmoothingMethod = MODE_LWMA;

//--- indicator buffers
double ExtATRBuffer[];
double ExtTRBuffer[];

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
    PlotIndexSetString(0, PLOT_LABEL, "ATR");
    SetIndexBuffer(0, ExtATRBuffer);
    SetIndexBuffer(1, ExtTRBuffer, INDICATOR_CALCULATIONS);
    
    return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Custom indicator iteration function                            |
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
    int start = (prev_calculated > 0) ? prev_calculated - 1 : 0;
    for(int i = start; i < rates_total && !IsStopped(); i++)
    {
        if(i > 0)
            ExtTRBuffer[i] = MathMax(high[i], close[i-1]) - MathMin(low[i], close[i-1]);
        else
            ExtTRBuffer[i] = high[i] - low[i];
    }

    switch(InpSmoothingMethod)
    {
        case MODE_SMA:
            SimpleMAOnBuffer(rates_total, prev_calculated, 0, InpAtrPeriod, ExtTRBuffer, ExtATRBuffer);
            break;
        case MODE_EMA:
            ExponentialMAOnBuffer(rates_total, prev_calculated, 0, InpAtrPeriod, ExtTRBuffer, ExtATRBuffer);
            break;
        case MODE_SMMA: // This is RMA
            SmoothedMAOnBuffer(rates_total, prev_calculated, 0, InpAtrPeriod, ExtTRBuffer, ExtATRBuffer);
            break;
        case MODE_LWMA:
            LinearWeightedMAOnBuffer(rates_total, prev_calculated, 0, InpAtrPeriod, ExtTRBuffer, ExtATRBuffer);
            break;
    }
    
    return(rates_total);
}
//+------------------------------------------------------------------+
