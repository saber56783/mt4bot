import asyncio
import json
import logging
import websockets
from datetime import datetime, timezone
from typing import Dict, Optional
import httpx

logger = logging.getLogger(__name__)

class BinanceWebSocket:
    def __init__(self, monitor):
        self.monitor = monitor
        self.websocket = None
        self.reconnect_delay = 5
        self.max_reconnect_delay = 300
        self.running = False
    
    async def connect(self):
        self.running = True
        while self.running:
            try:
                logger.info("Connecting to Binance WebSocket...")
                uri = "wss://stream.binance.com:9443/ws/btcusdt@trade"
                self.websocket = await websockets.connect(uri)
                self.reconnect_delay = 5  # Reset delay on successful connection
                logger.info("Connected to Binance WebSocket")
                
                await self.listen()
                
            except Exception as e:
                logger.error(f"Binance WebSocket error: {e}")
                if self.running:
                    await asyncio.sleep(self.reconnect_delay)
                    self.reconnect_delay = min(self.reconnect_delay * 2, self.max_reconnect_delay)
    
    async def listen(self):
        try:
            while self.running and self.websocket:
                message = await self.websocket.recv()
                data = json.loads(message)
                
                # Extract price from trade message
                if 'p' in data:  # price field
                    price = float(data['p'])
                    timestamp = datetime.now(timezone.utc)
                    
                    await self.monitor.update_price("BTCUSDT", price, timestamp)
                    
        except websockets.exceptions.ConnectionClosed:
            logger.warning("Binance WebSocket connection closed")
        except Exception as e:
            logger.error(f"Error listening to Binance WebSocket: {e}")
    
    async def disconnect(self):
        self.running = False
        if self.websocket:
            await self.websocket.close()
            logger.info("Disconnected from Binance WebSocket")


class YahooPoller:
    def __init__(self, monitor, symbols: list, poll_interval_sec: int = 2):
        self.monitor = monitor
        self.symbols = symbols
        self.poll_interval_sec = poll_interval_sec
        self.running = False
        self.symbol_mapping = {
            "XAUUSD": "GC=F",  # Gold futures
            "NAS100": "^NDX"   # NASDAQ 100
        }
    
    async def start(self):
        self.running = True
        while self.running:
            try:
                await self.fetch_prices()
                await asyncio.sleep(self.poll_interval_sec)
                
            except Exception as e:
                logger.error(f"Yahoo poller error: {e}")
                await asyncio.sleep(self.poll_interval_sec)
    
    async def fetch_prices(self):
        async with httpx.AsyncClient() as client:
            for symbol in self.symbols:
                try:
                    yahoo_symbol = self.symbol_mapping.get(symbol, symbol)
                    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}"
                    
                    response = await client.get(url, timeout=10)
                    response.raise_for_status()
                    
                    data = response.json()
                    
                    # Extract current price from Yahoo Finance API
                    if data.get("chart") and data["chart"].get("result"):
                        result = data["chart"]["result"][0]
                        
                        # Try to get current price from different fields
                        current_price = None
                        if "meta" in result:
                            current_price = result["meta"].get("regularMarketPrice") or \
                                          result["meta"].get("lastClosePrice") or \
                                          result["meta"].get("previousClose")
                        
                        if current_price:
                            timestamp = datetime.now(timezone.utc)
                            await self.monitor.update_price(symbol, float(current_price), timestamp)
                        else:
                            logger.warning(f"Could not extract price for {symbol} from response")
                    else:
                        logger.warning(f"No data received for {symbol}")
                        
                except Exception as e:
                    logger.error(f"Error fetching price for {symbol}: {e}")
    
    def stop(self):
        self.running = False
        logger.info("Yahoo poller stopped")