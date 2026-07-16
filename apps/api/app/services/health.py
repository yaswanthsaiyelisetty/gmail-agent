from collections.abc import Awaitable
from typing import Literal, cast

from fastapi import FastAPI
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.schemas.health import DependencyHealth, ReadinessResponse


class HealthService:
    async def check(self, app: FastAPI) -> ReadinessResponse:
        database_status: Literal["ok", "unavailable"] = "unavailable"
        redis_status: Literal["ok", "unavailable"] = "unavailable"

        engine: AsyncEngine | None = getattr(app.state, "db_engine", None)
        redis: Redis | None = getattr(app.state, "redis", None)

        if engine is not None:
            try:
                async with engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
                database_status = "ok"
            except Exception:
                database_status = "unavailable"

        if redis is not None:
            try:
                if await cast(Awaitable[bool], redis.ping()):
                    redis_status = "ok"
            except Exception:
                redis_status = "unavailable"

        overall: Literal["ok", "unavailable"] = (
            "ok" if database_status == redis_status == "ok" else "unavailable"
        )
        return ReadinessResponse(
            status=overall,
            dependencies=DependencyHealth(database=database_status, redis=redis_status),
        )


def get_health_service() -> HealthService:
    return HealthService()
