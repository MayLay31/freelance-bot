"""Клавиатуры общих экранов."""
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from config.settings import messages


def main_menu() -> ReplyKeyboardMarkup:
    """Главное меню: «Оставить заявку» и «Частые вопросы»."""
    keyboard = [
        [KeyboardButton(text=messages.start.buttons.apply)],
        [KeyboardButton(text=messages.start.buttons.faq)],
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)
