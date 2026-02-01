//+------------------------------------------------------------------+
//|                                          {{STRATEGY_NAME}}.mq5 |
//|                        Copyright 2026, MT5-AlgoLab Discovery    |
//|                                   Generated from Python NNFX    |
//+------------------------------------------------------------------+
#property copyright "Copyright 2026, MT5-AlgoLab Discovery"
#property link      "https://github.com/your-repo/MT5-AlgoLab"
#property version   "1.00"
#property description "NNFX Strategy: {{STRATEGY_NAME}}"
#property description "Trigger: {{TRIGGER_NAME}}"
#property description "Confirmation: {{CONFIRMATION_NAME}}"
#property description "Baseline: {{BASELINE_NAME}}"
#property description "Volume: {{VOLUME_NAME}}"
#property description "Exit: {{EXIT_NAME}}"

//--- Include files
#include "indicators_library.mqh"
#include "nnfx_logic.mqh"
{{INDICATOR_INCLUDES}}

//+------------------------------------------------------------------+
//| Input Parameters                                                 |
//+------------------------------------------------------------------+
input group "=== Strategy Configuration ==="
input double   InpRiskPercent = 2.0;        // Risk per trade (%)
input double   InpATRMultiplier = 1.5;      // ATR multiplier for SL
input int      InpATRPeriod = 14;           // ATR period
input int      InpMaxHoldBars = 200;        // Max hold time (bars)
input bool     InpEnableBreakeven = true;   // Move SL to breakeven at TP1
input bool     InpPartialClose = true;      // Close 50% at TP1

input group "=== Indicator Parameters ==="
{{INDICATOR_PARAMS}}

input group "=== Trading Hours ==="
input bool     InpTradingHours = false;     // Enable trading hours filter
input int      InpStartHour = 0;            // Start hour (server time)
input int      InpEndHour = 24;             // End hour (server time)

input group "=== Magic Number ==="
input long     InpMagicNumber = {{MAGIC_NUMBER}}; // Magic number for this EA

//+------------------------------------------------------------------+
//| Global Variables                                                 |
//+------------------------------------------------------------------+
// Indicator handles
{{INDICATOR_HANDLES}}

// Position tracking
ulong          g_positionTicket = 0;
double         g_entryPrice = 0.0;
double         g_stopLoss = 0.0;
double         g_takeProfit1 = 0.0;
double         g_takeProfit2 = 0.0;
int            g_positionDirection = 0;      // 1 = long, -1 = short, 0 = none
int            g_entryBar = -1;
bool           g_partial1Closed = false;
bool           g_breakevenMoved = false;

// ATR handle
int            g_atrHandle = INVALID_HANDLE;

// Symbol info
double         g_point;
double         g_tickSize;
double         g_tickValue;
int            g_digits;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   // Initialize symbol info
   g_point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   g_tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   g_tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   g_digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);

   // Initialize ATR indicator
   g_atrHandle = iATR(_Symbol, PERIOD_CURRENT, InpATRPeriod);
   if(g_atrHandle == INVALID_HANDLE)
   {
      Print("ERROR: Failed to create ATR indicator handle");
      return(INIT_FAILED);
   }

   // Initialize strategy indicators
   {{INDICATOR_INIT}}

   // Verify all indicator handles are valid
   if(!ValidateIndicatorHandles())
   {
      Print("ERROR: One or more indicator handles failed to initialize");
      return(INIT_FAILED);
   }

   Print("{{STRATEGY_NAME}} initialized successfully");
   Print("Risk per trade: ", InpRiskPercent, "%");
   Print("ATR multiplier: ", InpATRMultiplier);

   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   // Release all indicator handles
   if(g_atrHandle != INVALID_HANDLE)
      IndicatorRelease(g_atrHandle);

   {{INDICATOR_RELEASE}}

   Print("{{STRATEGY_NAME}} deinitialized. Reason: ", reason);
}

//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
   // Wait for new bar
   static datetime lastBar = 0;
   datetime currentBar = iTime(_Symbol, PERIOD_CURRENT, 0);

   if(currentBar == lastBar)
      return;

   lastBar = currentBar;

   // Check if we have an open position
   bool hasPosition = PositionSelectByTicket(g_positionTicket);

   if(hasPosition)
   {
      // Manage existing position
      ManagePosition();
   }
   else
   {
      // Reset position tracking if closed
      if(g_positionTicket > 0)
      {
         g_positionTicket = 0;
         g_positionDirection = 0;
         g_entryBar = -1;
         g_partial1Closed = false;
         g_breakevenMoved = false;
      }

      // Check for new entry signal
      CheckForEntry();
   }
}

//+------------------------------------------------------------------+
//| Check for entry signals                                          |
//+------------------------------------------------------------------+
void CheckForEntry()
{
   // Apply trading hours filter
   if(InpTradingHours)
   {
      MqlDateTime dt;
      TimeToStruct(TimeCurrent(), dt);
      if(dt.hour < InpStartHour || dt.hour >= InpEndHour)
         return;
   }

   // Get current bar index
   int currentBarIndex = 0;

   // Check entry signal
   {{ENTRY_LOGIC}}

   // If signal detected, execute trade
   if(entrySignal != 0)
   {
      ExecuteTrade(entrySignal);
   }
}

//+------------------------------------------------------------------+
//| Execute trade                                                    |
//+------------------------------------------------------------------+
void ExecuteTrade(int signal)
{
   // Get ATR for stop loss calculation
   double atr[];
   ArraySetAsSeries(atr, true);
   if(CopyBuffer(g_atrHandle, 0, 0, 3, atr) < 3)
   {
      Print("ERROR: Failed to get ATR values");
      return;
   }

   double currentATR = atr[0];
   double slDistance = currentATR * InpATRMultiplier;

   // Get current price
   double price = (signal > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);

   // Calculate SL and TP levels
   double sl, tp1, tp2;
   if(signal > 0) // Long
   {
      sl = price - slDistance;
      tp1 = price + slDistance;        // 1:1 risk/reward for TP1
      tp2 = price + (slDistance * 2);  // 1:2 risk/reward for TP2
   }
   else // Short
   {
      sl = price + slDistance;
      tp1 = price - slDistance;
      tp2 = price - (slDistance * 2);
   }

   // Normalize price levels
   sl = NormalizeDouble(sl, g_digits);
   tp1 = NormalizeDouble(tp1, g_digits);
   tp2 = NormalizeDouble(tp2, g_digits);

   // Calculate position size (2% risk)
   double lotSize = CalculateLotSize(slDistance);

   if(lotSize <= 0)
   {
      Print("ERROR: Invalid lot size calculated: ", lotSize);
      return;
   }

   // Prepare trade request
   MqlTradeRequest request = {};
   MqlTradeResult result = {};

   request.action = TRADE_ACTION_DEAL;
   request.symbol = _Symbol;
   request.volume = lotSize;
   request.type = (signal > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   request.price = price;
   request.sl = sl;
   request.tp = tp1;  // Set initial TP to TP1
   request.deviation = 10;
   request.magic = InpMagicNumber;
   request.comment = "{{STRATEGY_NAME}}";

   // Send order
   if(!OrderSend(request, result))
   {
      Print("ERROR: OrderSend failed. Error: ", GetLastError());
      Print("Retcode: ", result.retcode);
      return;
   }

   if(result.retcode == TRADE_RETCODE_DONE)
   {
      g_positionTicket = result.order;
      g_entryPrice = price;
      g_stopLoss = sl;
      g_takeProfit1 = tp1;
      g_takeProfit2 = tp2;
      g_positionDirection = signal;
      g_entryBar = 0;
      g_partial1Closed = false;
      g_breakevenMoved = false;

      Print("TRADE OPENED: ", (signal > 0 ? "LONG" : "SHORT"),
            " | Lots: ", lotSize,
            " | Entry: ", price,
            " | SL: ", sl,
            " | TP1: ", tp1);
   }
   else
   {
      Print("ERROR: Trade failed. Retcode: ", result.retcode);
   }
}

//+------------------------------------------------------------------+
//| Manage open position                                             |
//+------------------------------------------------------------------+
void ManagePosition()
{
   g_entryBar++;

   // Check max hold time
   if(g_entryBar >= InpMaxHoldBars)
   {
      ClosePosition("Max hold time reached");
      return;
   }

   // Get current position info
   if(!PositionSelectByTicket(g_positionTicket))
      return;

   double currentPrice = (g_positionDirection > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);

   // Check if TP1 reached and partial close not done yet
   if(!g_partial1Closed && InpPartialClose)
   {
      bool tp1Hit = false;
      if(g_positionDirection > 0 && currentPrice >= g_takeProfit1)
         tp1Hit = true;
      else if(g_positionDirection < 0 && currentPrice <= g_takeProfit1)
         tp1Hit = true;

      if(tp1Hit)
      {
         double currentVolume = PositionGetDouble(POSITION_VOLUME);
         double closeVolume = NormalizeDouble(currentVolume / 2, 2);

         if(closeVolume > 0)
         {
            PartialClose(closeVolume);
            g_partial1Closed = true;

            // Move SL to breakeven if enabled
            if(InpEnableBreakeven && !g_breakevenMoved)
            {
               ModifyStopLoss(g_entryPrice);
               g_breakevenMoved = true;
               Print("Stop loss moved to breakeven: ", g_entryPrice);
            }
         }
      }
   }

   // Check exit signal
   {{EXIT_LOGIC}}

   if(exitSignal)
   {
      ClosePosition("Exit indicator signal");
   }
}

//+------------------------------------------------------------------+
//| Calculate lot size based on risk percentage                      |
//+------------------------------------------------------------------+
double CalculateLotSize(double slDistance)
{
   double accountBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   double riskAmount = accountBalance * (InpRiskPercent / 100.0);

   // Convert SL distance to pips
   double slPips = slDistance / g_point;

   // Calculate lot size
   double lotSize = riskAmount / (slPips * g_tickValue / g_tickSize);

   // Get symbol lot constraints
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lotStep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);

   // Normalize lot size
   lotSize = MathFloor(lotSize / lotStep) * lotStep;
   lotSize = MathMax(minLot, MathMin(maxLot, lotSize));

   return lotSize;
}

//+------------------------------------------------------------------+
//| Partial close position                                           |
//+------------------------------------------------------------------+
void PartialClose(double volume)
{
   MqlTradeRequest request = {};
   MqlTradeResult result = {};

   request.action = TRADE_ACTION_DEAL;
   request.position = g_positionTicket;
   request.symbol = _Symbol;
   request.volume = volume;
   request.type = (g_positionDirection > 0) ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   request.price = (g_positionDirection > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   request.deviation = 10;
   request.magic = InpMagicNumber;
   request.comment = "Partial close TP1";

   if(OrderSend(request, result))
   {
      if(result.retcode == TRADE_RETCODE_DONE)
         Print("PARTIAL CLOSE: 50% closed at TP1");
   }
}

//+------------------------------------------------------------------+
//| Modify stop loss                                                 |
//+------------------------------------------------------------------+
void ModifyStopLoss(double newSL)
{
   if(!PositionSelectByTicket(g_positionTicket))
      return;

   double currentTP = PositionGetDouble(POSITION_TP);

   MqlTradeRequest request = {};
   MqlTradeResult result = {};

   request.action = TRADE_ACTION_SLTP;
   request.position = g_positionTicket;
   request.symbol = _Symbol;
   request.sl = NormalizeDouble(newSL, g_digits);
   request.tp = currentTP;
   request.magic = InpMagicNumber;

   OrderSend(request, result);
}

//+------------------------------------------------------------------+
//| Close position completely                                        |
//+------------------------------------------------------------------+
void ClosePosition(string reason)
{
   if(!PositionSelectByTicket(g_positionTicket))
      return;

   MqlTradeRequest request = {};
   MqlTradeResult result = {};

   request.action = TRADE_ACTION_DEAL;
   request.position = g_positionTicket;
   request.symbol = _Symbol;
   request.volume = PositionGetDouble(POSITION_VOLUME);
   request.type = (g_positionDirection > 0) ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   request.price = (g_positionDirection > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   request.deviation = 10;
   request.magic = InpMagicNumber;
   request.comment = reason;

   if(OrderSend(request, result))
   {
      if(result.retcode == TRADE_RETCODE_DONE)
         Print("POSITION CLOSED: ", reason);
   }
}

//+------------------------------------------------------------------+
//| Validate all indicator handles                                   |
//+------------------------------------------------------------------+
bool ValidateIndicatorHandles()
{
   if(g_atrHandle == INVALID_HANDLE)
      return false;

   {{INDICATOR_VALIDATION}}

   return true;
}
