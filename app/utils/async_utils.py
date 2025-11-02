import asyncio
from dataclasses import dataclass


async def wait_with_stop(event: asyncio.Event, seconds: float) -> None:
    """Sleep for ``seconds`` or until ``event`` is set."""
    if seconds <= 0:
        return
    try:
        await asyncio.wait_for(event.wait(), timeout=seconds)
    except asyncio.TimeoutError:
        return


@dataclass
class ExponentialBackoff:
    initial: float = 1.0
    maximum: float = 30.0
    factor: float = 2.0

    def __post_init__(self) -> None:
        self._current = self.initial

    def reset(self) -> None:
        self._current = self.initial

    def next(self) -> float:
        value = self._current
        self._current = min(self.maximum, self._current * self.factor)
        return value
