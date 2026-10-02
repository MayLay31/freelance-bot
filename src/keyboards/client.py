"""Клавиатуры анкеты клиента."""
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from config.settings import messages


def cancel_keyboard() -> ReplyKeyboardMarkup:
    """Кнопка «Отмена» для шагов анкеты."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=messages.form.cancel)]],
        resize_keyboard=True,
    )


def confirm_keyboard() -> ReplyKeyboardMarkup:
    """Кнопки подтверждения: «Отправить» и «Отмена»."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=messages.form.submit)],
            [KeyboardButton(text=messages.form.cancel)],
        ],
        resize_keyboard=True,
    )
