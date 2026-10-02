"""Настройка loguru: пишем в файл с ротацией и дублируем в stdout."""
import sys
from pathlib import Path

from loguru import logger

from config.settings import settings


def _setup_logger() -> None:
    """Инициализация логгера. Вызывается один раз при импорте."""
    # Убираем дефолтный хендлер loguru
    logger.remove()

    # Windows-консоль по умолчанию в cp1252 и падает на кириллице —
    # переводим stdout в UTF-8. В Docker/Linux это no-op.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # Stdout — для docker logs
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format=log_format,
        colorize=True,
    )

    # Файл с ротацией
    logs_dir = Path("logs")
    logs_dir.mkdir(parents=True, exist_ok=True)

    logger.add(
        logs_dir / "bot.log",
        level=settings.log_level,
        format=log_format,
        rotation="10 MB",
        retention=5,
        encoding="utf-8",
        enqueue=True,
    )


_setup_logger()