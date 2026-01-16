//+------------------------------------------------------------------+
//|                                                   LogicLink.mq5 |
//|                                  Copyright 2026, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2026, MetaQuotes Ltd."
#property link      "https://www.mql5.com"
#property version   "1.00"

input int      InpPort = 5556; // Server port

int            server_socket = INVALID_HANDLE;
int            client_socket = INVALID_HANDLE;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   server_socket = SocketCreate();
   if(server_socket == INVALID_HANDLE)
   {
      Print("SocketCreate failed: ", GetLastError());
      return(INIT_FAILED);
   }

   if(!SocketBind(server_socket, InpPort))
   {
      Print("SocketBind failed: ", GetLastError());
      SocketClose(server_socket);
      return(INIT_FAILED);
   }

   if(!SocketListen(server_socket, 5))
   {
      Print("SocketListen failed: ", GetLastError());
      SocketClose(server_socket);
      return(INIT_FAILED);
   }

   Print("LogicLink server started on port ", InpPort);
   EventSetTimer(1);
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
   if(server_socket != INVALID_HANDLE) SocketClose(server_socket);
   if(client_socket != INVALID_HANDLE) SocketClose(client_socket);
}

//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
}

//+------------------------------------------------------------------+
//| Timer function                                                   |
//+------------------------------------------------------------------+
void OnTimer()
{
   if(client_socket == INVALID_HANDLE)
   {
      client_socket = SocketAccept(server_socket);
      if(client_socket != INVALID_HANDLE)
      {
         Print("Client connected");
      }
   }
   else
   {
      uint len = SocketIsReadable(client_socket);
      if(len > 0)
      {
         uchar buffer[];
         ArrayResize(buffer, (int)len);
         uint read = SocketRead(client_socket, buffer, len, 100);
         if(read > 0)
         {
            string request = CharArrayToString(buffer, 0, (int)read);
            string response = HandleRequest(request);
            if(response != "")
            {
               uchar res_buffer[];
               StringToCharArray(response, res_buffer, 0, WHOLE_ARRAY, CP_UTF8);
               SocketSend(client_socket, res_buffer, ArraySize(res_buffer));
            }
         }
      }
      
      if(!SocketIsConnected(client_socket))
      {
         Print("Client disconnected");
         SocketClose(client_socket);
         client_socket = INVALID_HANDLE;
      }
   }
}

//+------------------------------------------------------------------+
//| Handle Request                                                   |
//+------------------------------------------------------------------+
string HandleRequest(string request)
{
   // Basic protocol: ACTION|SYMBOL|PERIOD|NAME|BUFFER|COUNT|PARAM1,PARAM2,...
   // Example: GET_CUSTOM|EURUSD|60|ALMA|0|1000|9,0.85,6
   
   string parts[];
   int count = StringSplit(request, '|', parts);
   if(count < 6) return "ERROR|INVALID_REQUEST";
   
   string action = parts[0];
   string symbol = parts[1];
   ENUM_TIMEFRAMES tf = (ENUM_TIMEFRAMES)StringToInteger(parts[2]);
   string name = parts[3];
   int buffer_idx = (int)StringToInteger(parts[4]);
   int data_count = (int)StringToInteger(parts[5]);
   
   if(action == "GET_CUSTOM")
   {
      string params_str[];
      int params_count = 0;
      if(count > 6)
      {
         params_count = StringSplit(parts[6], ',', params_str);
      }
      
      int handle = INVALID_HANDLE;
      
      // We need to pass parameters as individual arguments to iCustom.
      // Since MQL5 doesn't support variable arguments in a dynamic way for iCustom,
      // we handle common parameter counts manually.
      
      if(params_count == 0) 
         handle = iCustom(symbol, tf, name);
      else if(params_count == 1) 
         handle = iCustom(symbol, tf, name, StringToDouble(params_str[0]));
      else if(params_count == 2) 
         handle = iCustom(symbol, tf, name, StringToDouble(params_str[0]), StringToDouble(params_str[1]));
      else if(params_count == 3) 
         handle = iCustom(symbol, tf, name, StringToDouble(params_str[0]), StringToDouble(params_str[1]), StringToDouble(params_str[2]));
      else if(params_count == 4) 
         handle = iCustom(symbol, tf, name, StringToDouble(params_str[0]), StringToDouble(params_str[1]), StringToDouble(params_str[2]), StringToDouble(params_str[3]));
      else if(params_count == 5) 
         handle = iCustom(symbol, tf, name, StringToDouble(params_str[0]), StringToDouble(params_str[1]), StringToDouble(params_str[2]), StringToDouble(params_str[3]), StringToDouble(params_str[4]));
      
      if(handle == INVALID_HANDLE) return "ERROR|HANDLE_FAILED";
      
      double data[];
      int copied = CopyBuffer(handle, buffer_idx, 0, data_count, data);
      IndicatorRelease(handle);
      
      if(copied <= 0) return "ERROR|COPY_FAILED";
      
      string res = "OK|";
      for(int i=0; i<copied; i++)
      {
         res += DoubleToString(data[i], 8);
         if(i < copied-1) res += ",";
      }
      return res;
   }
   
   return "ERROR|UNKNOWN_ACTION";
}
