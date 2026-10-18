"""Уведомления администратору о новых заявках."""
import asyncio

from aiogram import Bot

from config.settings import messages, settings
from src.repositories.models import Application
from src.utils.logger import logger

# Сколько раз пытаться доставить уведомление и пауза между попытками (сек).
NOTIFY_ATTEMPTS = 3
NOTIFY_RETRY_DELAY = 1.0


def format_application(application: Application) -> str:
    """Отрисовать шаблон admin.new_application под конкретную заявку."""
    return messages.admin.new_application.format(
        public_id=application.public_id,
        name=application.name,
        contact=application.contact,
        description=application.description,
        tech_spec=application.tech_spec or messages.form.empty,
        budget=application.budget or messages.form.empty,
        deadline=application.deadline or messages.form.empty,
        extra=application.extra or messages.form.empty,
        tg_username=application.tg_username or messages.form.empty,
        tg_user_id=application.tg_user_id,
    )


async def notify_new_application(bot: Bot, application: Application) -> bool:
    """Отправить владельцу сообщение о заявке; True — если доставлено."""
    text = format_application(application)

    for attempt in range(1, NOTIFY_ATTEMPTS + 1):
        try:
            await bot.send_message(settings.admin_tg_id, text)
        except Exception:
            logger.exception(
                "Не удалось уведомить админа (попытка {}/{}): public_id={}",
                attempt,
                NOTIFY_ATTEMPTS,
                application.public_id,
            )
            if attempt < NOTIFY_ATTEMPTS:
                await asyncio.sleep(NOTIFY_RETRY_DELAY * attempt)
            continue

        logger.info(
            "Уведомление админу отправлено: public_id={} admin_id={}",
            application.public_id,
            settings.admin_tg_id,
        )
        return True

    # Заявка уже в БД: владелец увидит её в /list, даже если пуш не прошёл.
    logger.error(
        "Уведомление не доставлено за {} попыток: public_id={}; "
        "заявка сохранена в БД, проверьте /list",
        NOTIFY_ATTEMPTS,
        application.public_id,
    )
    return False
