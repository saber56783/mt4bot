from __future__ import annotations

import logging
from functools import partial
from typing import Callable, Dict, List, Type

from app.adapters import BinanceAggTradeAdapter, DataSourceAdapter, YahooQuoteAdapter
from app.config import Settings

AdapterFactory = Callable[[], DataSourceAdapter]

ADAPTER_REGISTRY: Dict[str, Type[DataSourceAdapter]] = {
    "binance": BinanceAggTradeAdapter,
    "yahoo": YahooQuoteAdapter,
}


class DataSourceFactory:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.logger = logging.getLogger("services.data_source_factory")

    def build_chain(self, symbol: str) -> List[AdapterFactory]:
        adapter_names = self.settings.data_sources.get(symbol.upper(), [])
        factories: List[AdapterFactory] = []
        for name in adapter_names:
            adapter_cls = ADAPTER_REGISTRY.get(name.lower())
            if not adapter_cls:
                self.logger.error(
                    "unknown adapter", extra={"symbol": symbol, "adapter": name}
                )
                continue
            factories.append(
                partial(adapter_cls, symbol=symbol, poll_interval=self.settings.poll_interval_sec)
            )

        if not factories:
            fallback_cls = YahooQuoteAdapter
            self.logger.warning(
                "no valid adapters configured, using fallback",
                extra={"symbol": symbol, "fallback": fallback_cls.__name__},
            )
            factories.append(
                partial(fallback_cls, symbol=symbol, poll_interval=self.settings.poll_interval_sec)
            )

        return factories
