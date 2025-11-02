
//+------------------------------------------------------------------+
//|                                                  AlertBridge.mq4 |
//|                      Copyright 2023, Your Name (or Company)      |
//|                                       https://www.example.com    |
//+------------------------------------------------------------------+
#property copyright "Copyright 2023, Your Name (or Company)"
#property link      "https://www.example.com"
#property version   "1.00"
#property strict

#include <WinUser32.mqh>

input string InpBackendUrl = "http://localhost:8088/ingest/mt4";
input string InpApiKey = "mt4_ingest_secret";
input int InpSendInterval = 1; // in seconds
input string InpSymbols = "XAUUSD,BTCUSD,NAS100";

string symbols[];
long lastSendTime = 0;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   StringSplit(InpSymbols, ',', symbols);
   for(int i = 0; i < ArraySize(symbols); i++)
   {
      Print("Subscribing to ", symbols[i]);
   }
   EventSetTimer(InpSendInterval);
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
}

//+------------------------------------------------------------------+
//| Timer function                                                   |
//+------------------------------------------------------------------+
void OnTimer()
{
   if(TimeCurrent() - lastSendTime < InpSendInterval)
   {
      return;
   }
      
   for(int i = 0; i < ArraySize(symbols); i++)
   {
      MqlTick tick;
      if(SymbolInfoTick(symbols[i], tick))
      {
         string jsonData = StringFormat("{\"symbol\": \"%s\", \"bid\": %f, \"ask\": %f, \"ts\": %d, \"broker\": \"TMGM-Live\"}",
                                        symbols[i], tick.bid, tick.ask, TimeCurrent());
         SendRequest(jsonData);
      }
   }
   lastSendTime = TimeCurrent();
}


//+------------------------------------------------------------------+
//| Send request to backend                                          |
//+------------------------------------------------------------------+
void SendRequest(string data)
{
   string headers = "Content-Type: application/json\r\nAuthorization: Bearer " + InpApiKey;
   char post[], result[];
   StringToCharArray(data, post);
   int res = WebRequest("POST", InpBackendUrl, headers, 5000, post, result, headers);

   if(res == -1)
   {
      Print("Error in WebRequest: ", GetLastError());
   }
   else
   {
      Print("Request sent, server response: ", CharArrayToString(result));
   }
}
