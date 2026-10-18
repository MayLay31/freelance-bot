"""Проверка приёмки MVP (раздел 15 PROJECT_SPEC.md).

Запуск:     python -m tests.check_acceptance
Результат:  tests/_result_acceptance.txt (+ stdout)

Сквозной прогон на временных БД/файлах (data/_check.*): меню и FAQ, анкета,
БД/Excel/уведомление, админ-команды, антиспам, устойчивость к кривому вводу и
логи. Пункт про docker compose здесь не проверяется (нет Docker).
"""
import asyncio
import os
from pathlib import Path
from unittest.mock import AsyncMock

# Путь Excel задаём ДО импорта config.settings
os.environ["EXCEL_PATH"] = "data/_check.xlsx"

from loguru import logger  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

from config.settings import messages, settings  # noqa: E402
from src.handlers.admin import cmd_export, cmd_list, cmd_status, cmd_view  # noqa: E402
from src.handlers.client import (  # noqa: E402
    process_cancel,
    process_name,
    process_submit,
    start_form,
)
from src.handlers.common import cmd_faq, cmd_start  # noqa: E402
from src.integrations.excel import SHEET_NAME  # noqa: E402
from src.middlewares.antispam import AntispamMiddleware  # noqa: E402
from src.services import application as service_module  # noqa: E402
from src.states.application import ApplicationForm  # noqa: E402
from tests.common import (  # noqa: E402
    ResultReport,
    cleanup_files,
    fake_bot,
    fake_message,
    fill_form,
    last_answer,
    new_fsm_context,
    temp_repository,
)

CHECK_EXCEL = "data/_check.xlsx"


async def _broken_excel(*args, **kwargs):
    """Имитация сбоя Excel (асинхронная, как append_application_async)."""
    raise RuntimeError("excel down")


async def main() -> None:
    report = ResultReport("acceptance")
    cleanup_files(CHECK_EXCEL)

    # 1) /start показывает приветствие и меню
    bot = fake_bot()
    message = fake_message(100, "/start", bot)
    await cmd_start(message)
    report.check("START_TEXT", last_answer(message) == messages.start.greeting)
    keyboard = message.answer.call_args.kwargs.get("reply_markup")
    buttons = [button.text for row in keyboard.keyboard for button in row]
    report.check(
        "START_MENU_BUTTONS",
        buttons == [messages.start.buttons.apply, messages.start.buttons.faq],
    )

    # 2) FAQ работает
    message = fake_message(100, messages.start.buttons.faq, bot)
    await cmd_faq(message)
    report.check("FAQ_WORKS", messages.faq[0].q in last_answer(message))

    async with temp_repository() as repo:
        # 3) анкета проходится до конца, заявка в БД
        state = new_fsm_context(100)
        submit = await fill_form(bot, state, 100)
        await process_submit(submit, state, repo)
        applications = await repo.get_all()
        report.check("FORM_THANKS", last_answer(submit) == messages.form.thanks)
        report.check("APPLICATION_IN_DB", len(applications) == 1)
        public_id = applications[0].public_id

        # 5) владелец получает уведомление
        report.check("ADMIN_NOTIFIED", bot.send_message.await_count == 1)
        report.check(
            "NOTIFICATION_TO_ADMIN",
            bot.send_message.call_args.args[0] == settings.admin_tg_id,
        )

        # 6) Excel обновляется
        workbook = load_workbook(settings.excel_path)
        report.check("EXCEL_UPDATED", workbook[SHEET_NAME].max_row == 2)

        # 4) отмена на шаге работает
        cancel_state = new_fsm_context(101)
        await start_form(
            fake_message(101, messages.start.buttons.apply, bot), cancel_state
        )
        await process_name(fake_message(101, "Иван", bot), cancel_state)
        cancel = fake_message(101, messages.form.cancel, bot)
        await process_cancel(cancel, cancel_state)
        report.check("CANCEL_WORKS", last_answer(cancel) == messages.form.cancelled)
        report.check("CANCEL_CLEARS_STATE", await cancel_state.get_state() is None)

        # 7) админ-команды: /list, /view, /status, /export
        message = fake_message(settings.admin_tg_id, "/list")
        await cmd_list(message, repo)
        report.check("LIST_WORKS", public_id in last_answer(message))

        message = fake_message(settings.admin_tg_id, f"/view {public_id}")
        await cmd_view(message, repo)
        report.check("VIEW_WORKS", "Иван Тестов" in last_answer(message))

        message = fake_message(settings.admin_tg_id, f"/status {public_id} in_progress")
        await cmd_status(message, repo)
        stored = await repo.get_by_public_id(public_id)
        report.check("STATUS_WORKS", stored.status == "in_progress")

        message = fake_message(settings.admin_tg_id, "/export")
        await cmd_export(message, repo)
        report.check(
            "EXPORT_WORKS",
            last_answer(message)
            == messages.admin.export_done.format(path=settings.excel_path),
        )

    # 9) бот не падает от кривого ввода
    async with temp_repository() as repo:
        message = fake_message(settings.admin_tg_id, "/view что-попало")
        await cmd_view(message, repo)
        report.check(
            "GARBAGE_VIEW_HANDLED", last_answer(message) == messages.admin.not_found
        )

        message = fake_message(settings.admin_tg_id, "/status 1 nonexistent")
        await cmd_status(message, repo)
        report.check(
            "GARBAGE_STATUS_HANDLED", last_answer(message) == messages.errors.invalid
        )

        state = new_fsm_context(102)
        await start_form(fake_message(102, messages.start.buttons.apply, bot), state)
        bad = fake_message(102, "И", bot)
        await process_name(bad, state)
        report.check(
            "SHORT_NAME_SHOWS_ERROR", last_answer(bad) == messages.errors.invalid
        )
        report.check(
            "FORM_STATE_UNCHANGED",
            await state.get_state() == ApplicationForm.name.state,
        )

    # 8) антиспам срабатывает
    middleware = AntispamMiddleware()
    handler = AsyncMock(return_value="ok")
    for index in range(settings.antispam_msg_per_min):
        await middleware(handler, fake_message(103, f"msg {index}"), {})
    flooded = fake_message(103, "flood")
    result = await middleware(handler, flooded, {})
    report.check(
        "ANTISPAM_WORKS",
        result is None and last_answer(flooded) == messages.errors.antispam,
    )

    # 6b) Excel упал — заявка в БД не теряется
    async with temp_repository() as repo:
        original = service_module.append_application_async
        service_module.append_application_async = _broken_excel
        try:
            created = await service_module.create_application(
                repo,
                {
                    "name": "Пётр",
                    "contact": "@petr",
                    "description": "Тестовая задача для приёмки",
                    "tech_spec": None,
                    "budget": None,
                    "deadline": None,
                    "extra": None,
                },
                tg_user_id=104,
                tg_username=None,
            )
        finally:
            service_module.append_application_async = original
        report.check("EXCEL_FAIL_SWALLOWED", created.public_id is not None)
        report.check("EXCEL_FAIL_KEEPS_APPLICATION", len(await repo.get_all()) == 1)

    # 11) логи пишутся в файл и в stdout
    logger.info("acceptance-check-marker")
    await asyncio.sleep(1)  # дать loguru записать в файл (enqueue)
    log_text = Path("logs/bot.log").read_text(encoding="utf-8")
    report.check("LOG_FILE_WORKS", "acceptance-check-marker" in log_text)
    report.check("LOG_SINKS_COUNT", len(logger._core.handlers) == 2)

    cleanup_files(CHECK_EXCEL)
    report.finish()


asyncio.run(main())
