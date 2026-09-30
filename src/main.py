"""Точка входа. Пока заглушка — проверяем, что каркас, конфиг и логгер работают."""
from config.settings import settings
from src.utils.logger import logger


def main() -> None:
    """Запуск бота (пока только проверка каркаса)."""
    logger.info("Bot skeleton is starting...")
    logger.info("DB path: {}", settings.db_path)
    logger.info("Excel path: {}", settings.excel_path)
    logger.info("Admin TG ID: {}", settings.admin_tg_id)
    logger.info("Log level: {}", settings.log_level)
    logger.info("Bot skeleton ok")


if __name__ == "__main__":
    main()
