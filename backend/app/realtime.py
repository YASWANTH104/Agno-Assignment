from __future__ import annotations

from typing import Any

import socketio

from app.core.config import get_settings


settings = get_settings()
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
)


async def broadcast(payload: dict[str, Any]) -> None:
    await sio.emit("agent_update", payload)
