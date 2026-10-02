"""Middleware работы с БД.

На каждый апдейт открывает сессию SQLAlchemy и кладёт в `data` готовый
репозиторий заявок. Хендлеры и сервисы не знают про SQLAlchemy —
они получают объект, реализующий интерфейс ApplicationRepository.
"""
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from src.repositories.sqlite import (
    SQLiteApplicationRepository,
    async_session_factory,
)
from src.utils.logger import logger


class DbSessionMiddleware(BaseMiddleware):
    """Открывает сессию БД и внедряет репозиторий заявок в data."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        """Обернуть обработку одного апдейта в сессию БД."""
        async with async_session_factory() as session:
            data["repo"] = SQLiteApplicationRepository(session)
            # DEBUG: инфраструктурный лог на КАЖДЫЙ апдейт — в INFO он шумит,
            # включать точечно при отладке (LOG_LEVEL=DEBUG).
            logger.debug("Сессия БД открыта, репозиторий внедрён в data")
            return await handler(event, data)
