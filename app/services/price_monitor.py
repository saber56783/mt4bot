from __future__ import annotations

import asyncio
import logging
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Deque, Dict, List, Optional, Tuple

from app.config import Settings
from app.models import Direction, NotificationPayload, PriceEvent
from app.services.data_sources import AdapterFactory, DataSourceFactory
from app.services.notifier import WxPusherNotifier
from app.utils.async_utils import ExponentialBackoff, wait_with_stop


class PriceMonitor:
    def __init__(self, settings: Settings, notifier: WxPusherNotifier) -> None:
        self.settings = settings
        self.notifier = notifier
        self.logger = logging.getLogger("services.price_monitor")
        self.factory = DataSourceFactory(settings)
        self.stop_event = asyncio.Event()
        self.tasks: List[asyncio.Task] = []
        self.windows: Dict[str, Deque[PriceEvent]] = defaultdict(deque)
        self.metrics: Dict[str, Dict[str, object]] = {}
        self.last_notifications: Dict[Tuple[str, Direction], datetime] = {}
        self.lock = asyncio.Lock()

    async def start(self) -> None:
        if self.tasks:
            return
        self.stop_event.clear()
        for symbol in self.settings.symbols:
            factories = self.factory.build_chain(symbol)
            task = asyncio.create_task(
                self._run_symbol(symbol, factories), name=f"price-monitor:{symbol}"
            )
            self.tasks.append(task)
        self.logger.info("price monitor started", extra={"symbols": self.settings.symbols})

    async def stop(self) -> None:
        if not self.tasks:
            return
        self.stop_event.set()
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        self.tasks.clear()
        self.logger.info("price monitor stopped")

    async def _run_symbol(self, symbol: str, factories: List[AdapterFactory]) -> None:
        backoff = ExponentialBackoff(initial=1.0, maximum=60.0, factor=2.0)
        index = 0
        while not self.stop_event.is_set():
            factory = factories[index]
            adapter = factory()
            try:
                await adapter.run(self._handle_price_event, self.stop_event)
                backoff.reset()
                index = 0
            except asyncio.CancelledError:
                await adapter.shutdown()
                raise
            except Exception as exc:  # pylint: disable=broad-except
                wait_seconds = backoff.next()
                self.logger.warning(
                    "adapter error, switching",
                    extra={
                        "symbol": symbol,
                        "adapter": adapter.__class__.__name__,
                        "error": str(exc),
                        "backoff_sec": wait_seconds,
                    },
                )
                await adapter.shutdown()
                index = (index + 1) % len(factories)
                await wait_with_stop(self.stop_event, wait_seconds)
            else:
                await adapter.shutdown()

    async def _handle_price_event(self, event: PriceEvent) -> None:
        notification: Optional[NotificationPayload] = None
        window_delta = timedelta(seconds=self.settings.window_seconds)
        dedup_delta = timedelta(seconds=self.settings.dedup_seconds)
        threshold = self.settings.threshold_for(event.symbol)

        async with self.lock:
            window = self.windows[event.symbol]
            window.append(event)
            while window and event.timestamp - window[0].timestamp > window_delta:
                window.popleft()

            if not window:
                return

            reference = window[0]
            if reference.price == 0:
                return

            change_pct = ((event.price - reference.price) / reference.price) * 100
            direction = Direction.UP if change_pct >= 0 else Direction.DOWN

            self.metrics[event.symbol] = {
                "symbol": event.symbol,
                "current_price": event.price,
                "reference_price": reference.price,
                "change_pct": change_pct,
                "window_size": len(window),
                "updated_at": event.timestamp.isoformat(),
            }

            if abs(change_pct) >= threshold:
                key = (event.symbol, direction)
                last_sent = self.last_notifications.get(key)
                if last_sent is None or event.timestamp - last_sent >= dedup_delta:
                    self.last_notifications[key] = event.timestamp
                    notification = NotificationPayload(
                        symbol=event.symbol,
                        direction=direction,
                        change_pct=change_pct,
                        current_price=event.price,
                        reference_price=reference.price,
                        timestamp=event.timestamp,
                        uids=self.settings.wxpusher_uids,
                    )

        if notification:
            self.logger.info(
                "threshold triggered",
                extra={
                    "symbol": event.symbol,
                    "direction": notification.direction.value,
                    "change_pct": notification.change_pct,
                },
            )
            await self.notifier.send(notification)

    def get_metrics(self) -> Dict[str, Dict[str, object]]:
        return self.metrics
