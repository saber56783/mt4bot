from __future__ import annotations

from fastapi import FastAPI

from app.config import get_settings
from app.services.notifier import WxPusherNotifier
from app.services.price_monitor import PriceMonitor
from app.utils.logging import configure_logging

configure_logging()

settings = get_settings()
app = FastAPI(title="Market Monitor", version="1.0.0")
notifier = WxPusherNotifier(settings.wxpusher_app_token, settings.wxpusher_uids)
monitor = PriceMonitor(settings=settings, notifier=notifier)


@app.on_event("startup")
async def on_startup() -> None:
    await notifier.start()
    await monitor.start()


@app.on_event("shutdown")
async def on_shutdown() -> None:
    await monitor.stop()
    await notifier.stop()


@app.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok"}


@app.get("/metrics")
async def metrics() -> dict:
    return monitor.get_metrics()
