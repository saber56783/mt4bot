from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import List, Optional

import httpx

from app.models import NotificationPayload

WXPUSHER_URL = "https://wxpusher.zjiecode.com/api/send/message"


class WxPusherNotifier:
    def __init__(self, app_token: Optional[str], uids: List[str]) -> None:
        self.app_token = app_token
        self.uids = [uid for uid in uids if uid]
        self.logger = logging.getLogger("services.notifier")
        self._client: Optional[httpx.AsyncClient] = None
        self._lock = asyncio.Lock()

    @property
    def enabled(self) -> bool:
        return bool(self.app_token and self.uids)

    async def start(self) -> None:
        if not self.enabled:
            self.logger.warning("wxpusher disabled: missing token or uids")
            return
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(10.0))

    async def stop(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def send(self, payload: NotificationPayload) -> None:
        if not self.enabled:
            self.logger.info(
                "notification skipped: notifier disabled",
                extra={
                    "symbol": payload.symbol,
                    "direction": payload.direction.value,
                    "change_pct": payload.change_pct,
                },
            )
            return

        async with self._lock:
            if self._client is None:
                await self.start()
            assert self._client is not None  # for type checkers

            summary = f"{payload.symbol} {payload.direction.label} {abs(payload.change_pct):.2f}%"

            content_lines = [
                "### 行情提醒",
                f"- 品种：{payload.symbol}",
                f"- 方向：{payload.direction.label}",
                f"- 涨跌幅：{abs(payload.change_pct):.2f}%",
                f"- 当前价：{payload.current_price:.4f}",
                f"- 参考价：{payload.reference_price:.4f}",
                f"- 时间：{format_timestamp(payload.timestamp)}",
            ]
            data = {
                "appToken": self.app_token,
                "content": "\n".join(content_lines),
                "summary": summary,
                "contentType": 3,
                "uids": payload.uids,
            }

            try:
                response = await self._client.post(WXPUSHER_URL, json=data)
                response.raise_for_status()
                result = response.json()
                if result.get("code") != 1000:
                    self.logger.error(
                        "wxpusher responded with error",
                        extra={"result": result, "symbol": payload.symbol},
                    )
                else:
                    self.logger.info(
                        "notification sent",
                        extra={"symbol": payload.symbol, "direction": payload.direction.value},
                    )
            except httpx.HTTPError as exc:
                self.logger.exception(
                    "failed to send wxpusher notification",
                    extra={"symbol": payload.symbol, "error": str(exc)},
                )


def format_timestamp(dt: datetime) -> str:
    from datetime import timezone
    from zoneinfo import ZoneInfo

    tz = ZoneInfo("Asia/Shanghai")
    aware = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
    return aware.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S")
