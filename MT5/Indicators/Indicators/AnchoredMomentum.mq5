//+------------------------------------------------------------------+
//|                                           AnchoredMomentum.mq5 |
//|                     Based on LazyBear's Pine Script, converted |
//|                                      for MetaTrader 5 by Gemini |
//+------------------------------------------------------------------+
#property copyright "LazyBear / Converted by Gemini"
#property link      "https://www.tradingview.com/script/TBTFDWDq-Anchored-Momentum-LazyBear/"
#property version   "1.00"

#property indicator_separate_window
#property indicator_buffers 2
#property indicator_plots   2

//--- Plot "amom"
#property indicator_label1  "AMOM"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDodgerBlue
#property indicator_style1  STYLE_SOLID
#property indicator_width1  2

//--- Plot "amoms" (signal line)
#property indicator_label2  "Signal"
#property indicator_type2   DRAW_LINE
#property indicator_color2  clrRed
#property indicator_style2  STYLE_DOT
#property indicator_width2  1

//--- Input Parameters to match Settings.mqh
input int                AMOM_LB_l=8;     // Momentum Period
input int                AMOM_LB_sl=10;   // Signal Period
input bool               AMOM_LB_sm=true; // Smooth Momentum
input int                AMOM_LB_smp=5;   // Smoothing Period
input ENUM_APPLIED_PRICE AMOM_LB_src=PRICE_CLOSE; // Source

//--- Indicator Buffers
double amomBuffer[];
double amomsBuffer[];

//--- Handles
int smooth_handle;
int p_handle;
int sl_handle;

//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
{
    //--- Indicator buffers mapping
    SetIndexBuffer(0, amomBuffer, INDICATOR_DATA);
    SetIndexBuffer(1, amomsBuffer, INDICATOR_DATA);

    //--- Set plot labels
    PlotIndexSetString(0, PLOT_LABEL, "AMOM");
    PlotIndexSetString(1, PLOT_LABEL, "Signal");
    
    //--- Set plot empty values
    PlotIndexSetDouble(0, PLOT_EMPTY_VALUE, EMPTY_VALUE);
    PlotIndexSetDouble(1, PLOT_EMPTY_VALUE, EMPTY_VALUE);

    //--- Set indicator short name
    string short_name = StringFormat("AnchoredMomentum(%d, %d, %d)", AMOM_LB_l, AMOM_LB_sl, AMOM_LB_smp);
    IndicatorSetString(INDICATOR_SHORTNAME, short_name);
    
    //--- Smoothing handles
    if(AMOM_LB_sm)
    {
        smooth_handle = iMA(_Symbol, _Period, AMOM_LB_smp, 0, MODE_SMA, AMOM_LB_src);
        if(smooth_handle == INVALID_HANDLE)
        {
            Print("Error creating SMA smooth handle - error ", GetLastError());
            return(INIT_FAILED);
        }
    }

    int p_period = 2 * AMOM_LB_l + 1;
    p_handle = iMA(_Symbol, _Period, p_period, 0, MODE_SMA, AMOM_LB_src);
    if(p_handle == INVALID_HANDLE)
    {
        Print("Error creating SMA p_handle - error ", GetLastError());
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
    int to_copy = rates_total - prev_calculated;
    if (prev_calculated > 0) to_copy++;

    //--- Get source data
    double src_data[];
    int copied_src = CopySourceData(AMOM_LB_sm ? smooth_handle : -1, 0, 0, to_copy, src_data, close);
    if (copied_src != to_copy) return 0;
    ArraySetAsSeries(src_data, true);

    //--- Get SMA(p) data
    double p_data[];
    int copied_p = CopyBuffer(p_handle, 0, 0, to_copy, p_data);
    if(copied_p != to_copy) return 0;
    ArraySetAsSeries(p_data, true);

    //--- Main calculation loop
    int limit = rates_total - prev_calculated;
    if (prev_calculated == 0) limit -= (2*AMOM_LB_l+1 > AMOM_LB_smp ? 2*AMOM_LB_l+1 : AMOM_LB_smp);
    
    for(int i = limit; i >= 0; i--)
    {
        if(p_data[i] == 0) continue;
        amomBuffer[i] = 100 * ((src_data[i] / p_data[i]) - 1);
    }
    
    //--- Calculate signal line (SMA of amomBuffer)
    for(int i = rates_total - prev_calculated - AMOM_LB_sl; i >= 0; i--)
    {
       double sum = 0;
       for(int j = 0; j < AMOM_LB_sl; j++)
       {
          sum += amomBuffer[i+j];
       }
       amomsBuffer[i] = sum / AMOM_LB_sl;
    }

    return(rates_total);
}

//+------------------------------------------------------------------+
//| Helper for getting source data                                   |
//+------------------------------------------------------------------+
int CopySourceData(int handle, int buffer_num, int start_pos, int count, double &dest_array[], const double& close_array[])
{
    if(handle != -1) return CopyBuffer(handle, buffer_num, start_pos, count, dest_array);
    
    // If handle is -1, copy from price array
    ArrayResize(dest_array, count);
    for(int i=0; i<count; i++)
    {
        // This is a simplified fallback, ideally use iPrice
        dest_array[i] = close_array[start_pos + i];
    }
    return count;
}
