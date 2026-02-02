//+------------------------------------------------------------------+
//|                               Kuskus_Starlight_Indicator.mq5 |
//|                          Copyright 2025, Jared King & Gemini CLI |
//|                                        https://gemini.google.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, Jared King & Gemini CLI"
#property link      "https://gemini.google.com"
#property version   "1.00"
#property indicator_separate_window
#property indicator_buffers 1
#property indicator_plots   1

#property indicator_label1  "Kuskus"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrGreen
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

input int kuskus_range = 30;    // Range Periods
input double pricesmoothing = 0.3; // Price Smoothing
input double indexsmoothing = 0.3; // Index Smoothing

double KuskusBuffer[];

int OnInit()
{
    SetIndexBuffer(0, KuskusBuffer, INDICATOR_DATA);
    PlotIndexSetString(0, PLOT_LABEL, "Kuskus");
    IndicatorSetString(INDICATOR_SHORTNAME, "Kuskus Starlight");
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
    if(rates_total < kuskus_range) return 0;

    int begin = prev_calculated > 0 ? prev_calculated - 1 : 0;
    if (begin > 0) begin--; // Recalculate one more bar to be safe

    // Buffers to hold intermediate values, mimicking PineScript's series.
    double greatestrange_buf[]; ArrayResize(greatestrange_buf, rates_total);
    double extmapbuffer_buf[]; ArrayResize(extmapbuffer_buf, rates_total);
    double smoothedlocation_buf[]; ArrayResize(smoothedlocation_buf, rates_total);
    double fishindex_buf[]; ArrayResize(fishindex_buf, rates_total);
    double extmapbuffer1_buf[]; ArrayResize(extmapbuffer1_buf, rates_total);


    for (int i = begin; i < rates_total; i++)
    {
        if (i > 0) {
            greatestrange_buf[i] = greatestrange_buf[i-1];
            extmapbuffer_buf[i] = extmapbuffer_buf[i-1];
            extmapbuffer1_buf[i] = extmapbuffer1_buf[i-1];
        }

        double highesthigh = high[i];
        double lowestlow = low[i];
        for(int j=1; j<kuskus_range; j++)
        {
            if(i-j < 0) continue;
            if(high[i-j] > highesthigh) highesthigh = high[i-j];
            if(low[i-j] < lowestlow) lowestlow = low[i-j];
        }

        if ((highesthigh - lowestlow) != 0) {
            greatestrange_buf[i] = highesthigh - lowestlow;
        }

        double midprice = (high[i] + low[i]) / 2;
        double pricelocation = (greatestrange_buf[i] != 0) ? 2 * ((midprice - lowestlow) / greatestrange_buf[i]) - 1 : 0;

        extmapbuffer_buf[i] = (1 - pricesmoothing) * pricelocation + pricesmoothing * (i > 0 ? extmapbuffer_buf[i-1] : 0);

        if (extmapbuffer_buf[i] > 0.99) smoothedlocation_buf[i] = 0.99;
        else if (extmapbuffer_buf[i] < -0.99) smoothedlocation_buf[i] = -0.99;
        else smoothedlocation_buf[i] = extmapbuffer_buf[i];

        if (1 - smoothedlocation_buf[i] == 0) fishindex_buf[i] = 0;
        else fishindex_buf[i] = 0.5 * log((1 + smoothedlocation_buf[i]) / (1 - smoothedlocation_buf[i]));
        
        extmapbuffer1_buf[i] = (1 - indexsmoothing) * fishindex_buf[i] + indexsmoothing * (i > 0 ? extmapbuffer1_buf[i-1] : 0);

        KuskusBuffer[i] = extmapbuffer1_buf[i];
    }
    return(rates_total);
}
