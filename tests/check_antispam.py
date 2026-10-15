"""Проверка Этапа 8: антиспам (сообщения/заявки) и глобальный error-handler.

Запуск:     python -m tests.check_antispam
Результат:  tests/_result_antispam.txt (+ stdout)
"""
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from config.settings import messages, settings
from src.main import create_dispatcher, handle_error
from src.middlewares.antispam import AntispamMiddleware
from tests.common import ResultReport, fake_message, last_answer

MSG_LIMIT = settings.antispam_msg_per_min
APPLY_LIMIT = settings.antispam_apply_per_10min


async def check_message_limit(report: ResultReport) -> None:
    """Лимит «N сообщений в минуту» на пользователя."""
    middleware = AntispamMiddleware()
    handler = AsyncMock(return_value="ok")

    result = None
    for index in range(MSG_LIMIT):
        result = await middleware(handler, fake_message(1, f"msg {index}"), {})
    report.check("MESSAGES_UP_TO_LIMIT_PASS", result == "ok")
    report.check("HANDLER_CALLS_BEFORE_FLOOD", handler.await_count == MSG_LIMIT)

    flooded = fake_message(1, "flood")
    result = await middleware(handler, flooded, {})
    report.check("FLOOD_REFUSED", result is None)
    report.check("FLOOD_TEXT", last_answer(flooded) == messages.errors.antispam)
    report.check("FLOOD_HANDLER_NOT_CALLED", handler.await_count == MSG_LIMIT)

    other = await middleware(handler, fake_message(2, "hi"), {})
    report.check("OTHER_USER_NOT_AFFECTED", other == "ok")


async def check_apply_limit(report: ResultReport) -> None:
    """Лимит «M заявок за 10 минут» на пользователя."""
    middleware = AntispamMiddleware()
    handler = AsyncMock(return_value="ok")

    first = await middleware(handler, fake_message(3, messages.form.submit), {})
    report.check("FIRST_APPLY_PASS", first == "ok")

    second = fake_message(3, messages.form.submit)
    result = await middleware(handler, second, {})
    report.check("SECOND_APPLY_REFUSED", result is None)
    report.check("SECOND_APPLY_TEXT", last_answer(second) == messages.errors.antispam)


async def check_error_handler(report: ResultReport) -> None:
    """Глобальный error-handler: не бросает и логирует с трейсбеком."""
    event = MagicMock()
    event.exception = RuntimeError("boom-test-8")
    event.update = MagicMock()

    try:
        await handle_error(event)
        report.check("ERROR_HANDLER_NO_RAISE", True)
    except Exception:
        report.check("ERROR_HANDLER_NO_RAISE", False)

    await asyncio.sleep(1)  # дать loguru записать в файл (enqueue)
    log_text = Path("logs/bot.log").read_text(encoding="utf-8")
    report.check("ERROR_LOGGED_WITH_TRACEBACK", "boom-test-8" in log_text)

    dispatcher = create_dispatcher()
    report.check("ERROR_HANDLER_REGISTERED", len(dispatcher.errors.handlers) == 1)


async def main() -> None:
    report = ResultReport("antispam")
    await check_message_limit(report)
    await check_apply_limit(report)
    await check_error_handler(report)
    report.finish()


asyncio.run(main())
