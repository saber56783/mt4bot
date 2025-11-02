from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Awaitable, Callable, Optional

from app.models import PriceEvent

CallbackType = Callable[[PriceEvent], Awaitable[None]]


class DataSourceAdapter(ABC):
    """Base class for price data adapters."""

    def __init__(self, symbol: str, poll_interval: float = 2.0) -> None:
        self.symbol = symbol.upper()
        self.poll_interval = poll_interval
        self._logger = logging.getLogger(f"adapter.{self.name}")

    @property
    def logger(self) -> logging.Logger:
        return self._logger

    @property
    def name(self) -> str:
        return self.__class__.__name__.lower()

    @abstractmethod
    async def run(self, emit: CallbackType, stop_event: asyncio.Event) -> None:
        """Start streaming prices.

        Implementations should return only when ``stop_event`` is set or an unrecoverable
        error occurred that warrants a fallback to the next adapter.
        """

    async def shutdown(self) -> None:
        """Optional graceful shutdown hook."""

    async def wait_or_stop(self, stop_event: asyncio.Event, seconds: Optional[float]) -> None:
        if seconds is None:
            return
        if seconds <= 0:
            return
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            return
