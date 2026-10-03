"""Сквозная проверка конвейера: анкета -> БД -> Excel -> уведомление админу.

Запуск:     python -m tests.check_pipeline
Результат:  tests/_result_pipeline.txt (+ stdout)

Работаем на временных БД/файлах (data/_check.*), боевые не затрагиваем.
"""
import asyncio
import os

# Путь Excel задаём ДО импорта config.settings
os.environ["EXCEL_PATH"] = "data/_check.xlsx"

from openpyxl import load_workbook  # noqa: E402

import src.services.application as service_module  # noqa: E402
from config.settings import messages, settings  # noqa: E402
from src.handlers.client import process_submit  # noqa: E402
from src.integrations.excel import SHEET_NAME  # noqa: E402
from src.services.application import create_application  # noqa: E402
from tests.common import (  # noqa: E402
    ResultReport,
    cleanup_files,
    fake_bot,
    fill_form,
    last_answer,
    new_fsm_context,
    temp_repository,
)

CHECK_EXCEL = "data/_check.xlsx"

RAW = {
    "name": "Иван Тестов",
    "contact": "@ivan",
    "description": "Нужен бот для заявок",
    "tech_spec": None,
    "budget": "1000",
    "deadline": None,
    "extra": None,
}


def _broken_excel(*args, **kwargs):
    """Имитация сбоя Excel."""
    raise RuntimeError("excel down")


async def main() -> None:
    report = ResultReport("pipeline")
    cleanup_files(CHECK_EXCEL)

    # 1) Полный путь: анкета -> БД -> Excel -> уведомление админу
    async with temp_repository() as repo:
        bot = fake_bot()
        state = new_fsm_context(42)

        submit = await fill_form(bot, state, 42)
        await process_submit(submit, state, repo)

        report.check("THANKS_SENT", last_answer(submit) == messages.form.thanks)
        report.check("STATE_CLEARED", await state.get_state() is None)
        report.check("NOTIFY_CALLED", bot.send_message.await_count == 1)
        if bot.send_message.await_count:
            chat_id, text = bot.send_message.call_args.args
            report.check("NOTIFY_ADMIN_ID_OK", chat_id == settings.admin_tg_id)
            report.check("NOTIFY_HAS_NAME", "Иван Тестов" in text)

        applications = await repo.get_all()
        report.check("DB_COUNT", len(applications))

    report.check("EXCEL_EXISTS", os.path.exists(settings.excel_path))
    workbook = load_workbook(settings.excel_path)
    worksheet = workbook[SHEET_NAME]
    report.check("EXCEL_SHEET_OK", SHEET_NAME in workbook.sheetnames)
    report.check("EXCEL_ROWS", worksheet.max_row)  # заголовок + 1 заявка
    report.check("EXCEL_HEADER_BOLD", worksheet["A1"].font.bold is True)

    # 2) Сбой Excel не теряет заявку
    async with temp_repository() as repo:
        original = service_module.append_application
        service_module.append_application = _broken_excel
        try:
            application = await create_application(
                repo, RAW, tg_user_id=7, tg_username="x"
            )
            report.check("EXCEL_FAIL_SWALLOWED", application.public_id is not None)
        finally:
            service_module.append_application = original
        report.check("DB_COUNT_AFTER_FAIL", len(await repo.get_all()))

    cleanup_files(CHECK_EXCEL)
    report.finish()


asyncio.run(main())
