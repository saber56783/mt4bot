from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import List


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"

    @property
    def label(self) -> str:
        return "上涨" if self is Direction.UP else "下跌"


@dataclass(slots=True)
class PriceEvent:
    symbol: str
    price: float
    timestamp: datetime


@dataclass(slots=True)
class NotificationPayload:
    symbol: str
    direction: Direction
    change_pct: float
    current_price: float
    reference_price: float
    timestamp: datetime
    uids: List[str]
