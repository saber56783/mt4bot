from __future__ import annotations

import os
import re
from functools import lru_cache, cached_property
from typing import Dict, List, Optional

from pydantic import BaseSettings, Field, validator

DEFAULT_THRESHOLDS = {
    "XAUUSD": 0.3,
    "BTCUSDT": 1.0,
    "NAS100": 0.5,
}

DEFAULT_DATA_SOURCES = {
    "XAUUSD": ["yahoo"],
    "BTCUSDT": ["binance"],
    "NAS100": ["yahoo"],
}

SYMBOL_ALIASES = {
    "xauusd": "XAUUSD",
    "gold": "XAUUSD",
    "xau": "XAUUSD",
    "btcusdt": "BTCUSDT",
    "btc": "BTCUSDT",
    "nas100": "NAS100",
    "ndx": "NAS100",
    "nasdaq100": "NAS100",
}


class Settings(BaseSettings):
    wxpusher_app_token: Optional[str] = Field(default=None, env="WXPUSHER_APP_TOKEN")
    wxpusher_uids_raw: str = Field(default="", env="WXPUSHER_UIDS")
    symbols_raw: str = Field(default="XAUUSD,BTCUSDT,NAS100", env="SYMBOLS")
    window_sec: int = Field(default=300, env="WINDOW_SEC")
    dedup_sec: int = Field(default=600, env="DEDUP_SEC")
    thresholds_raw: str = Field(
        default="XAUUSD:0.3;BTCUSDT:1.0;NAS100:0.5", env="THRESHOLDS"
    )
    poll_interval_sec: float = Field(default=2.0, env="POLL_INTERVAL_SEC")
    data_sources_raw: str = Field(
        default="btc:binance;gold:yahoo;nas100:yahoo", env="DATA_SOURCES"
    )

    class Config:
        env_file = os.getenv("ENV_FILE", None)
        case_sensitive = False

    @validator("poll_interval_sec")
    def validate_poll_interval(cls, value: float) -> float:  # noqa: N805
        return max(0.5, value)

    @cached_property
    def wxpusher_uids(self) -> List[str]:
        return [uid.strip() for uid in self.wxpusher_uids_raw.split(",") if uid.strip()]

    @cached_property
    def symbols(self) -> List[str]:
        return [symbol.strip().upper() for symbol in self.symbols_raw.split(",") if symbol.strip()]

    @cached_property
    def thresholds(self) -> Dict[str, float]:
        parsed: Dict[str, float] = {}
        for part in filter(None, (segment.strip() for segment in self.thresholds_raw.split(";"))):
            if ":" not in part:
                continue
            key, value = part.split(":", 1)
            try:
                parsed[key.strip().upper()] = float(value.strip())
            except ValueError:
                continue
        for symbol, default_value in DEFAULT_THRESHOLDS.items():
            parsed.setdefault(symbol, default_value)
        return parsed

    @cached_property
    def data_sources(self) -> Dict[str, List[str]]:
        mapping: Dict[str, List[str]] = {}
        for part in filter(None, (segment.strip() for segment in self.data_sources_raw.split(";"))):
            if ":" not in part:
                continue
            alias, adapters_raw = part.split(":", 1)
            symbol = resolve_symbol_alias(alias.strip())
            if not symbol:
                continue
            adapters = [
                adapter.strip().lower()
                for adapter in re.split(r"[|,]", adapters_raw)
                if adapter.strip()
            ]
            if adapters:
                mapping[symbol] = adapters

        for symbol in self.symbols:
            mapping.setdefault(symbol, list(DEFAULT_DATA_SOURCES.get(symbol, ["yahoo"])))
        return mapping

    @property
    def window_seconds(self) -> int:
        return max(60, self.window_sec)

    @property
    def dedup_seconds(self) -> int:
        return max(60, self.dedup_sec)

    def threshold_for(self, symbol: str) -> float:
        return self.thresholds.get(symbol.upper(), DEFAULT_THRESHOLDS.get(symbol.upper(), 1.0))


@lru_cache()
def get_settings() -> Settings:
    return Settings()


def resolve_symbol_alias(value: str) -> Optional[str]:
    value_normalized = value.strip().upper()
    if not value_normalized:
        return None
    return SYMBOL_ALIASES.get(value_normalized.lower(), value_normalized)
