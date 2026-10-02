"""Фильтр «это админ?» — пропускает апдейты только от владельца."""
from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject

from config.settings import settings
from src.utils.logger import logger


class IsAdmin(BaseFilter):
    """Пропускает событие, только если его отправил админ из настроек."""

    async def __call__(self, event: TelegramObject) -> bool:
        """Вернуть True, если отправитель события — админ."""
        user = getattr(event, "from_user", None)
        is_admin = user is not None and user.id == settings.admin_tg_id
        logger.info(
            "Фильтр админа: user_id={} -> {}",
            getattr(user, "id", None),
            is_admin,
        )
        return is_admin
