"""Настройки приложения: читаем .env через pydantic-settings."""
from pathlib import Path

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
