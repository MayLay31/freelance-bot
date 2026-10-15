"""Антиспам: in-memory лимиты на сообщения и на заявки.

Для 1-5 юзеров достаточно памяти процесса; Redis и подобное — вне MVP
(раздел 9 PROJECT_SPEC.md).
"""
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from time import monotonic
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import Message

from config.settings import messages, settings
from src.utils.logger import logger

MESSAGE_WINDOW = 60.0  # окно лимита сообщений, сек
APPLY_WINDOW = 600.0  # окно лимита заявок, сек


class AntispamMiddleware(BaseMiddleware):
    """Не более N сообщений в минуту и M заявок за 10 минут на пользователя."""

    def __init__(self) -> None:
        self._messages: dict[int, deque[float]] = defaultdict(deque)
        self._applies: dict[int, deque[float]] = defaultdict(deque)

    @staticmethod
    def _is_exceeded(
        store: dict[int, deque[float]],
        user_id: int,
        now: float,
        window: float,
        limit: int,
    ) -> bool:
        """Обновить окно событий юзера и сказать, превышен ли лимит."""
        timestamps = store[user_id]
        while timestamps and now - timestamps[0] > window:
            timestamps.popleft()
        timestamps.append(now)
        return len(timestamps) > limit

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        """Проверить лимиты: отказать с текстом из messages.yaml или пропустить."""
        user = event.from_user
        if user is None:
            return await handler(event, data)

        now = monotonic()
        if self._is_exceeded(
            self._messages, user.id, now, MESSAGE_WINDOW, settings.antispam_msg_per_min
        ):
            logger.warning("Антиспам: флуд сообщениями от user_id={}", user.id)
            await event.answer(messages.errors.antispam)
            return None

        if event.text == messages.form.submit and self._is_exceeded(
            self._applies, user.id, now, APPLY_WINDOW, settings.antispam_apply_per_10min
        ):
            logger.warning("Антиспам: слишком частые заявки от user_id={}", user.id)
            await event.answer(messages.errors.antispam)
            return None

        return await handler(event, data)
