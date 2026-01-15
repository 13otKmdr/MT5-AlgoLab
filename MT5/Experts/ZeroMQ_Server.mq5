//+------------------------------------------------------------------+
//|                                              ZeroMQ_Server.mq5   |
//|                                  Discovery Engine MT5 Server     |
//|                   Handles commands from Python via ZeroMQ        |
//+------------------------------------------------------------------+
#property copyright "Discovery Engine"
#property version   "1.00"
#property strict

// Include ZeroMQ library
#include <Zmq/Zmq.mqh>

// Global variables
Context context("discovery");
Socket socket(context, ZMQ_REP);  // Reply socket

int timerPeriod = 100;  // Check for messages every 100ms
string bindAddress = "tcp://*:5555";

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   Print("=== ZeroMQ Discovery Server Starting ===");

   // Bind to socket
   if(!socket.bind(bindAddress))
   {
      Print("ERROR: Failed to bind to ", bindAddress);
      return INIT_FAILED;
   }

   Print("ZeroMQ Server bound to ", bindAddress);

   // Set timer for checking messages
   EventSetTimer(timerPeriod);

   Print("Server ready to receive commands");
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   Print("=== ZeroMQ Discovery Server Shutting Down ===");

   // Stop timer
   EventKillTimer();

   // Unbind and close socket
   socket.unbind(bindAddress);
   socket.disconnect(bindAddress);

   Print("Server stopped");
}

//+------------------------------------------------------------------+
//| Timer function - checks for incoming messages                    |
//+------------------------------------------------------------------+
void OnTimer()
{
   // Check for incoming messages (non-blocking)
   ZmqMsg request;

   if(socket.recv(request, true))  // Non-blocking receive
   {
      // Parse request
      string requestStr = request.getData();

      if(requestStr != "")
      {
         // Process command
         string response = ProcessCommand(requestStr);

         // Send response
         ZmqMsg reply(response);
         socket.send(reply);
      }
   }
}

//+------------------------------------------------------------------+
//| Process incoming command                                          |
//+------------------------------------------------------------------+
string ProcessCommand(string requestJson)
{
   // Parse JSON request
   JSONParser parser;
   JSONValue* root = parser.parse(requestJson);

   if(root == NULL)
   {
      return CreateErrorResponse("Invalid JSON");
   }

   JSONObject* obj = root;
   string action = obj.getString("action");
   JSONObject* payload = obj.getObject("payload");

   string response = "";

   // Route command
   if(action == "HEARTBEAT")
   {
      response = HandleHeartbeat();
   }
   else if(action == "LOAD_INDICATOR")
   {
      response = HandleLoadIndicator(payload);
   }
   else if(action == "GET_BUFFER")
   {
      response = HandleGetBuffer(payload);
   }
   else if(action == "GET_PRICE")
   {
      response = HandleGetPrice(payload);
   }
   else if(action == "RESET_CHART")
   {
      response = HandleResetChart();
   }
   else
   {
      response = CreateErrorResponse("Unknown action: " + action);
   }

   delete root;
   return response;
}

//+------------------------------------------------------------------+
//| Handle HEARTBEAT command                                          |
//+------------------------------------------------------------------+
string HandleHeartbeat()
{
   return "{\"status\":\"OK\",\"data\":\"ALIVE\"}";
}

//+------------------------------------------------------------------+
//| Handle LOAD_INDICATOR command                                    |
//+------------------------------------------------------------------+
string HandleLoadIndicator(JSONObject* payload)
{
   string indicatorName = payload.getString("indicator_name");
   JSONArray* params = payload.getArray("parameters");

   // Create indicator handle
   // Note: This is simplified - in production you'd need to handle different parameter types
   int handle = iCustom(_Symbol, _Period, indicatorName);

   if(handle == INVALID_HANDLE)
   {
      return CreateErrorResponse("Failed to load indicator: " + indicatorName);
   }

   string response = StringFormat("{\"status\":\"OK\",\"data\":{\"handle\":%d}}", handle);
   return response;
}

//+------------------------------------------------------------------+
//| Handle GET_BUFFER command                                         |
//+------------------------------------------------------------------+
string HandleGetBuffer(JSONObject* payload)
{
   string indicatorName = payload.getString("indicator_name");
   JSONArray* params = payload.getArray("parameters");
   int bufferIndex = (int)payload.getInt("buffer_index");
   int count = (int)payload.getInt("count");
   int startPos = payload.hasKey("start_pos") ? (int)payload.getInt("start_pos") : 0;

   // Load indicator
   int handle = iCustom(_Symbol, _Period, indicatorName);

   if(handle == INVALID_HANDLE)
   {
      return CreateErrorResponse("Failed to load indicator: " + indicatorName);
   }

   // Copy buffer data
   double buffer[];
   ArraySetAsSeries(buffer, true);

   int copied = CopyBuffer(handle, bufferIndex, startPos, count, buffer);

   if(copied <= 0)
   {
      IndicatorRelease(handle);
      return CreateErrorResponse("Failed to copy buffer data");
   }

   // Convert buffer to JSON array
   string dataArray = "[";
   for(int i = 0; i < copied; i++)
   {
      if(i > 0) dataArray += ",";
      dataArray += DoubleToString(buffer[i], 8);
   }
   dataArray += "]";

   // Release indicator
   IndicatorRelease(handle);

   string response = "{\"status\":\"OK\",\"data\":" + dataArray + "}";
   return response;
}

//+------------------------------------------------------------------+
//| Handle GET_PRICE command                                          |
//+------------------------------------------------------------------+
string HandleGetPrice(JSONObject* payload)
{
   string symbol = payload.hasKey("symbol") && payload.getString("symbol") != ""
                   ? payload.getString("symbol") : _Symbol;

   string timeframeStr = payload.getString("timeframe");
   ENUM_TIMEFRAMES timeframe = StringToTimeframe(timeframeStr);

   string priceType = payload.getString("price_type");
   int count = (int)payload.getInt("count");
   int startPos = payload.hasKey("start_pos") ? (int)payload.getInt("start_pos") : 0;

   // Get price data
   double prices[];
   ArraySetAsSeries(prices, true);

   int copied = 0;

   if(priceType == "OPEN")
      copied = CopyOpen(symbol, timeframe, startPos, count, prices);
   else if(priceType == "HIGH")
      copied = CopyHigh(symbol, timeframe, startPos, count, prices);
   else if(priceType == "LOW")
      copied = CopyLow(symbol, timeframe, startPos, count, prices);
   else if(priceType == "CLOSE")
      copied = CopyClose(symbol, timeframe, startPos, count, prices);
   else
      return CreateErrorResponse("Invalid price type: " + priceType);

   if(copied <= 0)
   {
      return CreateErrorResponse("Failed to copy price data");
   }

   // Convert prices to JSON array
   string dataArray = "[";
   for(int i = 0; i < copied; i++)
   {
      if(i > 0) dataArray += ",";
      dataArray += DoubleToString(prices[i], _Digits);
   }
   dataArray += "]";

   string response = "{\"status\":\"OK\",\"data\":" + dataArray + "}";
   return response;
}

//+------------------------------------------------------------------+
//| Handle RESET_CHART command                                        |
//+------------------------------------------------------------------+
string HandleResetChart()
{
   // Remove all objects from chart
   ObjectsDeleteAll(0);

   // Remove all indicators
   int total = ChartIndicatorsTotal(0, 0);
   for(int i = total - 1; i >= 0; i--)
   {
      string name = ChartIndicatorName(0, 0, i);
      ChartIndicatorDelete(0, 0, name);
   }

   ChartRedraw();

   return "{\"status\":\"OK\",\"data\":\"Chart reset complete\"}";
}

//+------------------------------------------------------------------+
//| Create error response JSON                                        |
//+------------------------------------------------------------------+
string CreateErrorResponse(string errorMsg)
{
   return "{\"status\":\"ERROR\",\"error\":\"" + errorMsg + "\"}";
}

//+------------------------------------------------------------------+
//| Convert string to timeframe enum                                  |
//+------------------------------------------------------------------+
ENUM_TIMEFRAMES StringToTimeframe(string tf)
{
   if(tf == "M1")  return PERIOD_M1;
   if(tf == "M5")  return PERIOD_M5;
   if(tf == "M15") return PERIOD_M15;
   if(tf == "M30") return PERIOD_M30;
   if(tf == "H1")  return PERIOD_H1;
   if(tf == "H4")  return PERIOD_H4;
   if(tf == "D1")  return PERIOD_D1;
   if(tf == "W1")  return PERIOD_W1;
   if(tf == "MN1") return PERIOD_MN1;

   return PERIOD_CURRENT;
}

//+------------------------------------------------------------------+
//| Simple JSON Parser (Basic implementation)                        |
//| Note: For production, use a full-featured JSON library          |
//+------------------------------------------------------------------+
class JSONValue
{
};

class JSONObject : public JSONValue
{
private:
   string keys[];
   string values[];
   int count;

public:
   JSONObject() : count(0) {}

   void addPair(string key, string value)
   {
      ArrayResize(keys, count + 1);
      ArrayResize(values, count + 1);
      keys[count] = key;
      values[count] = value;
      count++;
   }

   string getString(string key)
   {
      for(int i = 0; i < count; i++)
      {
         if(keys[i] == key)
            return values[i];
      }
      return "";
   }

   long getInt(string key)
   {
      return StringToInteger(getString(key));
   }

   double getDouble(string key)
   {
      return StringToDouble(getString(key));
   }

   bool hasKey(string key)
   {
      for(int i = 0; i < count; i++)
      {
         if(keys[i] == key)
            return true;
      }
      return false;
   }

   JSONObject* getObject(string key)
   {
      // Simplified - return empty object
      return new JSONObject();
   }

   JSONArray* getArray(string key)
   {
      // Simplified - return empty array
      return new JSONArray();
   }
};

class JSONArray : public JSONValue
{
private:
   string values[];
   int count;

public:
   JSONArray() : count(0) {}

   void add(string value)
   {
      ArrayResize(values, count + 1);
      values[count] = value;
      count++;
   }

   string get(int index)
   {
      if(index >= 0 && index < count)
         return values[index];
      return "";
   }

   int size() { return count; }
};

class JSONParser
{
public:
   JSONValue* parse(string json)
   {
      // Very basic parser - in production use a proper JSON library
      JSONObject* obj = new JSONObject();

      // Remove whitespace and braces
      json = StringTrimLeft(json);
      json = StringTrimRight(json);

      if(StringLen(json) < 2)
         return obj;

      if(StringGetCharacter(json, 0) == '{')
         json = StringSubstr(json, 1);
      if(StringGetCharacter(json, StringLen(json)-1) == '}')
         json = StringSubstr(json, 0, StringLen(json)-1);

      // Simple key-value extraction
      // This is a placeholder - use a proper JSON library in production

      return obj;
   }
};
//+------------------------------------------------------------------+
