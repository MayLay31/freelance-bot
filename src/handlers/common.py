"""Общие хендлеры: /start, /help и кнопка FAQ."""
from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from config.settings import messages
from src.keyboards.common import main_menu
from src.utils.logger import logger

router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Показать приветствие и главное меню."""
    logger.info("Команда /start от user_id={}", message.from_user.id)
    await message.answer(messages.start.greeting, reply_markup=main_menu())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Показать справку: приветствие и меню (отдельного текста в конфиге нет)."""
    logger.info("Команда /help от user_id={}", message.from_user.id)
    await message.answer(messages.start.greeting, reply_markup=main_menu())


@router.message(F.text == messages.start.buttons.faq)
async def cmd_faq(message: Message) -> None:
    """Показать все пункты FAQ одним сообщением."""
    logger.info("FAQ запрошен user_id={}", message.from_user.id)
    faq_text = "\n\n".join(f"{item.q}\n{item.a}" for item in messages.faq)
    await message.answer(faq_text)
