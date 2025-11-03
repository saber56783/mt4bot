from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import asyncio
import os
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import json
import websockets
import httpx
from dotenv import load_dotenv

from .data_sources import BinanceWebSocket, YahooPoller
from .notification import WxPusherNotifier
from .monitor import PriceMonitor

load_dotenv()

app = FastAPI(title="Market Monitor Bot", version="1.0.0")

# Global instances
binance_ws: Optional[BinanceWebSocket] = None
yahoo_poller: Optional[YahooPoller] = None
notifier: Optional[WxPusherNotifier] = None
monitor: Optional[PriceMonitor] = None

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    global binance_ws, yahoo_poller, notifier, monitor
    
    logger.info("Starting Market Monitor Bot...")
    
    # Initialize notification service
    notifier = WxPusherNotifier()
    
    # Initialize data sources
    symbols = os.getenv("SYMBOLS", "XAUUSD,BTCUSDT,NAS100").split(",")
    window_sec = int(os.getenv("WINDOW_SEC", "300"))
    dedup_sec = int(os.getenv("DEDUP_SEC", "600"))
    poll_interval_sec = int(os.getenv("POLL_INTERVAL_SEC", "2"))
    
    # Parse thresholds
    thresholds_str = os.getenv("THRESHOLDS", "XAUUSD:0.30,BTCUSDT:1.00,NAS100:0.50")
    thresholds = {}
    for item in thresholds_str.split():
        if ":" in item:
            symbol, threshold = item.split(":", 1)
            thresholds[symbol.strip()] = float(threshold.strip())
    
    # Initialize monitor
    monitor = PriceMonitor(
        window_sec=window_sec,
        dedup_sec=dedup_sec,
        thresholds=thresholds,
        notifier=notifier
    )
    
    # Start data sources
    if "BTCUSDT" in symbols:
        binance_ws = BinanceWebSocket(monitor)
        asyncio.create_task(binance_ws.connect())
        logger.info("Started Binance WebSocket for BTCUSDT")
    
    yahoo_symbols = [s for s in symbols if s in ["XAUUSD", "NAS100"]]
    if yahoo_symbols:
        yahoo_poller = YahooPoller(monitor, yahoo_symbols, poll_interval_sec)
        asyncio.create_task(yahoo_poller.start())
        logger.info(f"Started Yahoo poller for {yahoo_symbols}")
    
    logger.info("Market Monitor Bot started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    global binance_ws, yahoo_poller
    
    logger.info("Shutting down Market Monitor Bot...")
    
    if binance_ws:
        await binance_ws.disconnect()
    
    if yahoo_poller:
        yahoo_poller.stop()
    
    logger.info("Market Monitor Bot shut down")

@app.get("/healthz")
async def health_check():
    """Health check endpoint"""
    global monitor
    
    status = {
        "ok": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "symbols": []
    }
    
    if monitor:
        for symbol, data in monitor.price_data.items():
            status["symbols"].append({
                "symbol": symbol,
                "last_price": data.get("current_price"),
                "last_update": data.get("last_update")
            })
    
    return JSONResponse(content=status)

@app.get("/test/push")
async def test_push(symbol: str = "BTCUSDT", direction: str = "up", change_pct: float = 1.5):
    """Test push notification endpoint"""
    global notifier
    
    if not notifier:
        raise HTTPException(status_code=500, detail="Notifier not initialized")
    
    test_message = {
        "symbol": symbol,
        "direction": direction,
        "change_pct": change_pct,
        "price": 50000.0 if symbol == "BTCUSDT" else 2000.0,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    success = await notifier.send_notification(test_message)
    
    if success:
        return {"status": "success", "message": "Test notification sent"}
    else:
        return {"status": "error", "message": "Failed to send test notification"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8088)