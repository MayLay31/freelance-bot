"""Точка входа: собираем Bot, Dispatcher, роутеры и запускаем long polling."""
import asyncio

from aiogram import Bot, Dispatcher

from config.settings import settings
from src.handlers import admin as admin_handlers
from src.handlers import client as client_handlers
from src.handlers import common as common_handlers
from src.middlewares.db import DbSessionMiddleware
from src.utils.logger import logger


def create_dispatcher() -> Dispatcher:
    """Собрать Dispatcher: подключить мидлвари и зарегистрировать роутеры."""
    dispatcher = Dispatcher()

    # На каждый апдейт открываем сессию БД и кладём репозиторий в data
    dispatcher.update.outer_middleware(DbSessionMiddleware())

    # Роутеры
    dispatcher.include_router(common_handlers.router)
    dispatcher.include_router(client_handlers.router)
    dispatcher.include_router(admin_handlers.router)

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
