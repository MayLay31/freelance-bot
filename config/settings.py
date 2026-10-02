"""Настройки приложения и тексты бота.

Настройки (секреты, пути) читаются из .env через pydantic-settings,
тексты — из config/messages.yaml (загружаются и валидируются Pydantic).
"""
from pathlib import Path

import yaml
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Типизированные настройки бота."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Telegram ---
    bot_token: str
    admin_tg_id: int

    # --- Пути ---
    db_path: Path = Path("data/applications.db")
    excel_path: Path = Path("data/applications.xlsx")

    # --- Логи ---
    log_level: str = "INFO"

    # --- Антиспам ---
    antispam_msg_per_min: int = 5
    antispam_apply_per_10min: int = 1


# Единственный экземпляр настроек на всё приложение
settings = Settings()


# ---------------------------------------------------------------------------
# Тексты бота из config/messages.yaml
# ---------------------------------------------------------------------------

class FaqItem(BaseModel):
    """Один вопрос-ответ для раздела FAQ."""

    q: str
    a: str


class StartButtons(BaseModel):
    """Подписи кнопок стартового сообщения."""

    faq: str
    apply: str


class StartMessages(BaseModel):
    """Тексты стартового экрана."""

    greeting: str
    buttons: StartButtons


class FormMessages(BaseModel):
    """Тексты анкеты клиента (FSM)."""

    ask_name: str
    ask_contact: str
    ask_description: str
    ask_tech_spec: str
    ask_budget: str
    ask_deadline: str
    ask_extra: str
    confirm: str
    cancel: str
    submit: str
    thanks: str
    cancelled: str
    empty: str


class AdminMessages(BaseModel):
    """Тексты уведомлений админу и админ-команд."""

    new_application: str
    list_header: str
    not_found: str
    status_changed: str
    export_done: str


class ErrorMessages(BaseModel):
    """Тексты сообщений об ошибках."""

    antispam: str
    too_long: str
    invalid: str


class Messages(BaseModel):
    """Все тексты бота одним объектом."""

    start: StartMessages
    faq: list[FaqItem]
    form: FormMessages
    admin: AdminMessages
    errors: ErrorMessages


MESSAGES_PATH = Path(__file__).with_name("messages.yaml")


def _load_messages(path: Path = MESSAGES_PATH) -> Messages:
    """Прочитать и провалидировать тексты бота из YAML-файла."""
    # Ленивый импорт логгера: logger.py сам импортирует settings,
    # поэтому импорт на уровне модуля дал бы циклическую зависимость.
    from src.utils.logger import logger

    with path.open("r", encoding="utf-8") as file:
        raw = yaml.safe_load(file)

    loaded = Messages.model_validate(raw)
    logger.info("Тексты бота загружены из {}", path)
    return loaded


# Единственный экземпляр текстов на всё приложение
messages = _load_messages()
