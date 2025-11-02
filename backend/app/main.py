
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
import datetime
import asyncio
from collections import deque
import os
import logging
from logging.handlers import RotatingFileHandler

# Environment variables
APP_ENV = os.getenv("APP_ENV", "dev")
TZ = os.getenv("TZ", "Asia/Shanghai")
SYMBOLS = os.getenv("SYMBOLS", "XAUUSD,BTCUSD,NAS100").split(',')
WINDOW_SEC = int(os.getenv("WINDOW_SEC", 300))
DEDUP_SEC = int(os.getenv("DEDUP_SEC", 600))
THRESHOLDS = {item.split(':')[0]: float(item.split(':')[1]) for item in os.getenv("THRESHOLDS", "XAUUSD:0.3;BTCUSD:1.0;NAS100:0.5").split(';')}
WXPUSHER_APP_TOKEN = os.getenv("WXPUSHER_APP_TOKEN")
WXPUSHER_UIDS = os.getenv("WXPUSHER_UIDS", "").split(',')
API_KEY = os.getenv("API_KEY", "mt4_ingest_secret")

# Logging
log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
log_handler = RotatingFileHandler('app.log', maxBytes=10*1024*1024, backupCount=5)
log_handler.setFormatter(log_formatter)
logger = logging.getLogger()
logger.setLevel(logging.INFO if APP_ENV == 'prod' else logging.DEBUG)
logger.addHandler(log_handler)


app = FastAPI()

# Data storage
price_data = {symbol: deque() for symbol in SYMBOLS}
last_notification = {symbol: {"direction": None, "timestamp": 0} for symbol in SYMBOLS}


class MT4Ticker(BaseModel):
    symbol: str
    bid: float
    ask: float
    ts: int
    broker: str


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/ingest/mt4")
async def ingest_mt4(ticker: MT4Ticker, request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or auth_header != f"Bearer {API_KEY}":
        raise HTTPException(status_code=401, detail="Unauthorized")

    if ticker.symbol not in SYMBOLS:
        raise HTTPException(status_code=400, detail=f"Symbol {ticker.symbol} not monitored")

    now = datetime.datetime.now().timestamp()
    price_data[ticker.symbol].append({"price": (ticker.bid + ticker.ask) / 2, "timestamp": now})

    # Clean up old data
    while price_data[ticker.symbol] and price_data[ticker.symbol][0]["timestamp"] < now - WINDOW_SEC:
        price_data[ticker.symbol].popleft()

    await check_threshold(ticker.symbol)

    return {"status": "ok"}


async def check_threshold(symbol: str):
    if len(price_data[symbol]) < 2:
        return

    current_price = price_data[symbol][-1]["price"]
    oldest_price = price_data[symbol][0]["price"]
    change_percent = ((current_price - oldest_price) / oldest_price) * 100

    direction = "up" if change_percent > 0 else "down"
    abs_change_percent = abs(change_percent)

    if abs_change_percent >= THRESHOLDS[symbol]:
        now = datetime.datetime.now().timestamp()
        last_notif = last_notification[symbol]
        if last_notif["direction"] != direction or now - last_notif["timestamp"] > DEDUP_SEC:
            await send_notification(symbol, direction, abs_change_percent, current_price)
            last_notification[symbol] = {"direction": direction, "timestamp": now}


async def send_notification(symbol: str, direction: str, change_percent: float, current_price: float):
    if not WXPUSHER_APP_TOKEN or not WXPUSHER_UIDS:
        logger.error("WxPusher credentials not set")
        return

    import httpx
    async with httpx.AsyncClient() as client:
        title = f"{symbol} {direction} {change_percent:.2f}%"
        content = f"Price: {current_price}, 5m change: {change_percent:.2f}%, Time: {datetime.datetime.now()}"
        
        payload = {
            "appToken": WXPUSHER_APP_TOKEN,
            "content": content,
            "summary": title,
            "contentType": 1,
            "uids": WXPUSHER_UIDS,
        }
        
        try:
            response = await client.post("https://wxpusher.zjiecode.com/api/send/message", json=payload)
            response.raise_for_status()
            logger.info(f"Notification sent for {symbol}: {title}")
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to send notification for {symbol}: {e.response.text}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8088)
