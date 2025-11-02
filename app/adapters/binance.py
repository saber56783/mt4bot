from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Optional

import websockets
from websockets.exceptions import ConnectionClosed

from app.adapters.base import CallbackType, DataSourceAdapter
from app.models import PriceEvent
from app.utils.async_utils import ExponentialBackoff


class BinanceAggTradeAdapter(DataSourceAdapter):
    """Binance WebSocket adapter for BTCUSDT aggTrade stream."""

    def __init__(self, symbol: str, poll_interval: float = 2.0, stream_symbol: Optional[str] = None) -> None:
        super().__init__(symbol=symbol, poll_interval=poll_interval)
        self.stream_symbol = (stream_symbol or symbol).lower()
        if not self.stream_symbol.endswith("usdt"):
            self.stream_symbol = f"{self.stream_symbol}usdt"

    async def run(self, emit: CallbackType, stop_event: asyncio.Event) -> None:
        url = f"wss://stream.binance.com:9443/ws/{self.stream_symbol}@aggTrade"
        backoff = ExponentialBackoff(initial=1.0, maximum=30.0, factor=2.0)

        while not stop_event.is_set():
            try:
                async with websockets.connect(url, ping_interval=20, ping_timeout=20) as websocket:
                    self.logger.info(
                        "connected", extra={"symbol": self.symbol, "url": url}
                    )
                    backoff.reset()
                    while not stop_event.is_set():
                        message = await websocket.recv()
                        data = json.loads(message)
                        price = float(data["p"])
                        event_time = datetime.fromtimestamp(data["E"] / 1000, tz=timezone.utc)
                        await emit(PriceEvent(symbol=self.symbol, price=price, timestamp=event_time))
            except asyncio.CancelledError:
                raise
            except (ConnectionClosed, OSError, websockets.InvalidStatusCode, json.JSONDecodeError) as exc:
                wait_seconds = backoff.next()
                self.logger.warning(
                    "connection error, retrying",
                    extra={"symbol": self.symbol, "error": str(exc), "backoff_sec": wait_seconds},
                )
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=wait_seconds)
                except asyncio.TimeoutError:
                    continue
            except Exception as exc:  # pylint: disable=broad-except
                wait_seconds = backoff.next()
                self.logger.exception(
                    "unexpected error, retrying",
                    extra={"symbol": self.symbol, "error": str(exc), "backoff_sec": wait_seconds},
                )
                try:
                    await asyncio.wait_for(stop_event.wait(), timeout=wait_seconds)
                except asyncio.TimeoutError:
                    continue
        self.logger.info("stop requested", extra={"symbol": self.symbol})
