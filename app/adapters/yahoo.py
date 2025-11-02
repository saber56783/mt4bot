from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Optional

import httpx

from app.adapters.base import CallbackType, DataSourceAdapter
from app.models import PriceEvent
from app.utils.async_utils import ExponentialBackoff


YAHOO_SYMBOL_MAP = {
    "XAUUSD": "XAUUSD=X",
    "GOLD": "XAUUSD=X",
    "NAS100": "^NDX",
    "NDX": "^NDX",
    "BTCUSDT": "BTC-USD",
}


class YahooQuoteAdapter(DataSourceAdapter):
    """Yahoo quote polling adapter."""

    def __init__(self, symbol: str, poll_interval: float = 2.0, ticker: Optional[str] = None) -> None:
        super().__init__(symbol=symbol, poll_interval=poll_interval)
        self.ticker = ticker or YAHOO_SYMBOL_MAP.get(symbol.upper(), symbol)

    async def run(self, emit: CallbackType, stop_event: asyncio.Event) -> None:
        url = "https://query1.finance.yahoo.com/v7/finance/quote"
        backoff = ExponentialBackoff(initial=1.0, maximum=20.0, factor=2.0)

        while not stop_event.is_set():
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
                    backoff.reset()
                    while not stop_event.is_set():
                        response = await client.get(url, params={"symbols": self.ticker})
                        response.raise_for_status()
                        payload = response.json()
                        result = payload.get("quoteResponse", {}).get("result", [])
                        if not result:
                            raise ValueError(f"Empty result for ticker {self.ticker}")

                        item = result[0]
                        price_field = (
                            item.get("regularMarketPrice")
                            or item.get("bid")
                            or item.get("ask")
                            or item.get("postMarketPrice")
                        )
                        if price_field is None:
                            raise ValueError(f"No price field in response for {self.ticker}")

                        price = float(price_field)
                        ts = item.get("regularMarketTime") or int(datetime.now(tz=timezone.utc).timestamp())
                        event_time = datetime.fromtimestamp(int(ts), tz=timezone.utc)

                        await emit(PriceEvent(symbol=self.symbol, price=price, timestamp=event_time))
                        await self.wait_or_stop(stop_event, self.poll_interval)
            except asyncio.CancelledError:
                raise
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                wait_seconds = backoff.next()
                self.logger.warning(
                    "request error, retrying",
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
