"""Уведомления администратору о новых заявках."""
from aiogram import Bot

from config.settings import messages, settings
from src.repositories.models import Application
from src.utils.logger import logger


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


async def notify_new_application(bot: Bot, application: Application) -> None:
    """Отправить владельцу сообщение о новой заявке."""
    await bot.send_message(settings.admin_tg_id, format_application(application))
    logger.info(
        "Уведомление админу отправлено: public_id={} admin_id={}",
        application.public_id,
        settings.admin_tg_id,
    )
