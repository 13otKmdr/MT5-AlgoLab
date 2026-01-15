//+------------------------------------------------------------------+
//|                                              ZeroMQ_Server.mq5   |
//|                        Discovery Engine - MQL5 Bridge Server     |
//|                                                                  |
//+------------------------------------------------------------------+
#property copyright "AlgoLab"
#property link      ""
#property version   "1.00"
#property strict

// Include ZeroMQ wrapper (you'll need to install mql-zmq library)
// Download from: https://github.com/dingmaotu/mql-zmq
#include <Zmq/Zmq.mqh>

input string   InpHost = "tcp://*:5555";          // ZeroMQ Server Address
input int      InpTimerMilliseconds = 1;          // Timer interval in milliseconds

// Global variables
Context context;
Socket socket(context, ZMQ_REP);
bool isConnected = false;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   Print("Discovery Engine - ZeroMQ Server initializing...");

   // Bind socket
   if(!socket.bind(InpHost))
   {
      Print("ERROR: Failed to bind ZeroMQ socket to ", InpHost);
      return INIT_FAILED;
   }

   isConnected = true;
   Print("SUCCESS: ZeroMQ Server bound to ", InpHost);

   // Set timer for checking messages
   EventSetMillisecondTimer(InpTimerMilliseconds);

   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   Print("Discovery Engine - ZeroMQ Server shutting down...");

   // Clean up
   EventKillTimer();
   socket.unbind(InpHost);
   socket.disconnect(InpHost);

   Print("ZeroMQ Server stopped. Reason: ", reason);
}

//+------------------------------------------------------------------+
//| Timer function - Check for incoming messages                     |
//+------------------------------------------------------------------+
void OnTimer()
{
   // Check if there's a message waiting (non-blocking)
   ZmqMsg request;

   // Non-blocking receive
   if(socket.recv(request, ZMQ_DONTWAIT))
   {
      string requestStr = request.getData();

      if(requestStr != "")
      {
         // Process request and generate response
         string responseStr = ProcessRequest(requestStr);

         // Send response
         ZmqMsg response(responseStr);
         socket.send(response);
      }
   }
}

//+------------------------------------------------------------------+
//| Process incoming JSON request                                    |
//+------------------------------------------------------------------+
string ProcessRequest(string requestJson)
{
   string response = "";

   // Parse JSON (simplified - in production use proper JSON parser)
   string action = ExtractJsonValue(requestJson, "action");

   Print("Received action: ", action);

   // Route to appropriate handler
   if(action == "HEARTBEAT")
   {
      response = HandleHeartbeat();
   }
   else if(action == "LOAD_INDICATOR")
   {
      response = HandleLoadIndicator(requestJson);
   }
   else if(action == "GET_BUFFER")
   {
      response = HandleGetBuffer(requestJson);
   }
   else if(action == "RESET_CHART")
   {
      response = HandleResetChart();
   }
   else if(action == "GET_PRICE_DATA")
   {
      response = HandleGetPriceData(requestJson);
   }
   else
   {
      response = "{\"status\":\"ERROR\",\"error\":\"Unknown action: " + action + "\"}";
   }

   return response;
}

//+------------------------------------------------------------------+
//| Handle HEARTBEAT command                                         |
//+------------------------------------------------------------------+
string HandleHeartbeat()
{
   return "{\"status\":\"OK\",\"message\":\"ALIVE\"}";
}

//+------------------------------------------------------------------+
//| Handle LOAD_INDICATOR command                                    |
//+------------------------------------------------------------------+
string HandleLoadIndicator(string requestJson)
{
   // Extract payload
   string indicatorName = ExtractNestedJsonValue(requestJson, "payload", "indicator_name");
   string symbol = ExtractNestedJsonValue(requestJson, "payload", "symbol");
   if(symbol == "") symbol = _Symbol;
   
   string tfStr = ExtractNestedJsonValue(requestJson, "payload", "timeframe");
   ENUM_TIMEFRAMES period = ParseTimeframe(tfStr);

   // Parse parameters array (simplified)
   string paramsStr = ExtractNestedJsonValue(requestJson, "payload", "parameters");

   // Create indicator handle
   int handle = iCustom(symbol, period, indicatorName);

   if(handle == INVALID_HANDLE)
   {
      return "{\"status\":\"ERROR\",\"error\":\"Failed to load indicator: " + indicatorName + "\"}";
   }

   Print("Loaded indicator: ", indicatorName, " on ", symbol, " handle: ", handle);

   return StringFormat("{\"status\":\"OK\",\"data\":{\"handle\":%d}}", handle);
}

//+------------------------------------------------------------------+
//| Handle GET_BUFFER command                                        |
//+------------------------------------------------------------------+
string HandleGetBuffer(string requestJson)
{
   // Extract payload values
   string indicatorName = ExtractNestedJsonValue(requestJson, "payload", "indicator_name");
   int bufferIndex = (int)StringToInteger(ExtractNestedJsonValue(requestJson, "payload", "buffer_index"));
   int count = (int)StringToInteger(ExtractNestedJsonValue(requestJson, "payload", "count"));
   
   string symbol = ExtractNestedJsonValue(requestJson, "payload", "symbol");
   if(symbol == "") symbol = _Symbol;
   
   string tfStr = ExtractNestedJsonValue(requestJson, "payload", "timeframe");
   ENUM_TIMEFRAMES period = ParseTimeframe(tfStr);

   // Parse parameters
   string paramsStr = ExtractNestedJsonValue(requestJson, "payload", "parameters");

   // Load indicator (simplified - should cache handles in production)
   int handle = iCustom(symbol, period, indicatorName);

   if(handle == INVALID_HANDLE)
   {
      return "{\"status\":\"ERROR\",\"error\":\"Failed to load indicator: " + indicatorName + "\"}";
   }

   // Copy buffer data
   double bufferData[];
   ArrayResize(bufferData, count);

   int copied = CopyBuffer(handle, bufferIndex, 0, count, bufferData);

   if(copied <= 0)
   {
      return "{\"status\":\"ERROR\",\"error\":\"Failed to copy buffer data\"}";
   }

   // Build JSON array response
   string dataArray = "[";
   for(int i = 0; i < copied; i++)
   {
      if(i > 0) dataArray += ",";
      dataArray += DoubleToString(bufferData[i], 8);
   }
   dataArray += "]";

   // Print("Retrieved ", copied, " values from buffer ", bufferIndex);

   return "{\"status\":\"OK\",\"data\":" + dataArray + "}";
}

//+------------------------------------------------------------------+
//| Handle GET_PRICE_DATA command - Get OHLC data                    |
//+------------------------------------------------------------------+
string HandleGetPriceData(string requestJson)
{
   int count = (int)StringToInteger(ExtractNestedJsonValue(requestJson, "payload", "count"));
   if(count <= 0) count = 1000;
   
   string symbol = ExtractNestedJsonValue(requestJson, "payload", "symbol");
   if(symbol == "") symbol = _Symbol;
   
   string tfStr = ExtractNestedJsonValue(requestJson, "payload", "timeframe");
   ENUM_TIMEFRAMES period = ParseTimeframe(tfStr);

   // Arrays to hold price data
   double closeData[], openData[], highData[], lowData[];
   datetime timeData[];

   ArrayResize(closeData, count);
   ArrayResize(openData, count);
   ArrayResize(highData, count);
   ArrayResize(lowData, count);
   ArrayResize(timeData, count);

   // Copy price data
   int copiedClose = CopyClose(symbol, period, 0, count, closeData);
   int copiedOpen = CopyOpen(symbol, period, 0, count, openData);
   int copiedHigh = CopyHigh(symbol, period, 0, count, highData);
   int copiedLow = CopyLow(symbol, period, 0, count, lowData);
   int copiedTime = CopyTime(symbol, period, 0, count, timeData);

   if(copiedClose <= 0)
   {
      return "{\"status\":\"ERROR\",\"error\":\"Failed to copy price data for " + symbol + "\"}";
   }

   // Build JSON response
   string response = "{\"status\":\"OK\",\"data\":{";

   // Close prices
   response += "\"close\":[";
   for(int i = 0; i < copiedClose; i++)
   {
      if(i > 0) response += ",";
      response += DoubleToString(closeData[i], 8);
   }
   response += "],";

   // Open prices
   response += "\"open\":[";
   for(int i = 0; i < copiedOpen; i++)
   {
      if(i > 0) response += ",";
      response += DoubleToString(openData[i], 8);
   }
   response += "],";

   // High prices
   response += "\"high\":[";
   for(int i = 0; i < copiedHigh; i++)
   {
      if(i > 0) response += ",";
      response += DoubleToString(highData[i], 8);
   }
   response += "],";

   // Low prices
   response += "\"low\":[";
   for(int i = 0; i < copiedLow; i++)
   {
      if(i > 0) response += ",";
      response += DoubleToString(lowData[i], 8);
   }
   response += "],";

   // Timestamps
   response += "\"time\":[";
   for(int i = 0; i < copiedTime; i++)
   {
      if(i > 0) response += ",";
      response += IntegerToString((long)timeData[i]);
   }
   response += "]}}";

   Print("Retrieved ", copiedClose, " price bars for ", symbol);

   return response;
}

//+------------------------------------------------------------------+
//| Handle RESET_CHART command                                       |
//+------------------------------------------------------------------+
string HandleResetChart()
{
   // Remove all indicators from chart
   ChartIndicatorsDelete(0);

   // Remove all objects from chart
   ObjectsDeleteAll(0);

   Print("Chart reset completed");

   return "{\"status\":\"OK\",\"message\":\"Chart reset successful\"}";
}

//+------------------------------------------------------------------+
//| Simple JSON value extractor (for simple key-value pairs)        |
//+------------------------------------------------------------------+
string ExtractJsonValue(string json, string key)
{
   string searchKey = "\"" + key + "\"";
   int startPos = StringFind(json, searchKey);

   if(startPos < 0) return "";

   // Find the colon after the key
   int colonPos = StringFind(json, ":", startPos);
   if(colonPos < 0) return "";

   // Find the opening quote of the value
   int valueStart = StringFind(json, "\"", colonPos);
   if(valueStart < 0) return "";

   valueStart++; // Move past the quote

   // Find the closing quote
   int valueEnd = StringFind(json, "\"", valueStart);
   if(valueEnd < 0) return "";

   return StringSubstr(json, valueStart, valueEnd - valueStart);
}

//+------------------------------------------------------------------+
//| Extract nested JSON value (payload.key)                          |
//+------------------------------------------------------------------+
string ExtractNestedJsonValue(string json, string parent, string key)
{
   string searchParent = "\"" + parent + "\"";
   int parentPos = StringFind(json, searchParent);

   if(parentPos < 0) return "";

   // Find the opening brace of the parent object
   int bracePos = StringFind(json, "{", parentPos);
   if(bracePos < 0) return "";

   // Extract substring from parent object onwards
   string subJson = StringSubstr(json, bracePos);

   // Now extract the key from this substring
   return ExtractJsonValue(subJson, key);
}

//+------------------------------------------------------------------+
//| Helper: Parse Timeframe String                                   |
//+------------------------------------------------------------------+
ENUM_TIMEFRAMES ParseTimeframe(string tf)
{
   if(tf == "M1") return PERIOD_M1;
   if(tf == "M5") return PERIOD_M5;
   if(tf == "M15") return PERIOD_M15;
   if(tf == "M30") return PERIOD_M30;
   if(tf == "H1") return PERIOD_H1;
   if(tf == "H4") return PERIOD_H4;
   if(tf == "D1") return PERIOD_D1;
   if(tf == "W1") return PERIOD_W1;
   if(tf == "MN1") return PERIOD_MN1;
   return _Period;
}
