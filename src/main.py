"""Точка входа: собираем Bot, Dispatcher, роутеры и запускаем long polling."""
import asyncio

from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent

from config.settings import settings
from src.handlers import admin as admin_handlers
from src.handlers import client as client_handlers
from src.handlers import common as common_handlers
from src.middlewares.antispam import AntispamMiddleware
from src.middlewares.db import DbSessionMiddleware
from src.utils.logger import logger


async def handle_error(event: ErrorEvent) -> None:
    """Глобальный обработчик ошибок: пишем в лог, бот продолжает работу."""
    logger.opt(exception=event.exception).error(
        "Ошибка при обработке апдейта: {}", event.exception
    )


def create_dispatcher() -> Dispatcher:
    """Собрать Dispatcher: мидлвари, роутеры и обработчик ошибок."""
    dispatcher = Dispatcher()

    # На каждый апдейт открываем сессию БД и кладём репозиторий в data
    dispatcher.update.outer_middleware(DbSessionMiddleware())
    # Антиспам на сообщения: лимиты по сообщениям и заявкам на пользователя
    dispatcher.message.middleware(AntispamMiddleware())

    # Роутеры
    dispatcher.include_router(common_handlers.router)
    dispatcher.include_router(client_handlers.router)
    dispatcher.include_router(admin_handlers.router)

    # Глобальный обработчик ошибок — бот не падает от исключений в апдейтах
    dispatcher.errors.register(handle_error)

    logger.info("Dispatcher собран: роутеров={}", len(dispatcher.sub_routers))
    return dispatcher


async def main() -> None:
    """Запустить бота в режиме long polling."""
    bot = Bot(token=settings.bot_token)
    dispatcher = create_dispatcher()

    logger.info("Бот запускается (long polling)")
    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())
