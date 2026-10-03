"""Проверка Этапа 7: админ-команды /list, /view, /status, /export.

Запуск:     python -m tests.check_admin
Результат:  tests/_result_admin.txt (+ stdout)
"""
import asyncio
import os

# Путь Excel задаём ДО импорта config.settings
os.environ["EXCEL_PATH"] = "data/_check.xlsx"

from openpyxl import load_workbook  # noqa: E402

from config.settings import messages, settings  # noqa: E402
from src.handlers.admin import (  # noqa: E402
    cmd_export,
    cmd_list,
    cmd_status,
    cmd_view,
    router,
)
from src.integrations.excel import SHEET_NAME  # noqa: E402
from src.services.application import create_application  # noqa: E402
from src.services.notifier import format_application  # noqa: E402
from tests.common import (  # noqa: E402
    ResultReport,
    cleanup_files,
    fake_message,
    last_answer,
    temp_repository,
)

CHECK_EXCEL = "data/_check.xlsx"
ADMIN_ID = settings.admin_tg_id

RAW = {
    "name": "Пётр Петров",
    "contact": "@petr",
    "description": "Нужен парсер",
    "tech_spec": None,
    "budget": "2000",
    "deadline": None,
    "extra": None,
}


async def main() -> None:
    report = ResultReport("admin")
    cleanup_files(CHECK_EXCEL)

    async with temp_repository() as repo:
        first = await create_application(repo, RAW, tg_user_id=1, tg_username="a")
        second = await create_application(repo, RAW, tg_user_id=2, tg_username="b")

        # /list
        message = fake_message(ADMIN_ID, "/list")
        await cmd_list(message, repo)
        text = last_answer(message)
        report.check("LIST_HAS_HEADER", messages.admin.list_header in text)
        report.check("LIST_HAS_FIRST", first.public_id in text)
        report.check("LIST_HAS_SECOND", second.public_id in text)

        # /view по public_id и по внутреннему id
        message = fake_message(ADMIN_ID, f"/view {first.public_id}")
        await cmd_view(message, repo)
        report.check(
            "VIEW_BY_PUBLIC_ID", last_answer(message) == format_application(first)
        )

        message = fake_message(ADMIN_ID, f"/view {second.id}")
        await cmd_view(message, repo)
        report.check(
            "VIEW_BY_INTERNAL_ID", last_answer(message) == format_application(second)
        )

        # /view: не найдено и без аргумента
        message = fake_message(ADMIN_ID, "/view 999999")
        await cmd_view(message, repo)
        report.check("VIEW_NOT_FOUND", last_answer(message) == messages.admin.not_found)

        message = fake_message(ADMIN_ID, "/view")
        await cmd_view(message, repo)
        report.check("VIEW_NO_ARG", last_answer(message) == messages.errors.invalid)

        # /status
        message = fake_message(ADMIN_ID, f"/status {first.public_id} done")
        await cmd_status(message, repo)
        report.check(
            "STATUS_CHANGED_TEXT",
            last_answer(message)
            == messages.admin.status_changed.format(
                public_id=first.public_id, status="done"
            ),
        )
        stored = await repo.get_by_public_id(first.public_id)
        report.check("STATUS_STORED", stored.status == "done")

        message = fake_message(ADMIN_ID, f"/status {first.public_id} bad_status")
        await cmd_status(message, repo)
        report.check("STATUS_INVALID", last_answer(message) == messages.errors.invalid)

        message = fake_message(ADMIN_ID, "/status 999999 done")
        await cmd_status(message, repo)
        report.check("STATUS_NOT_FOUND", last_answer(message) == messages.admin.not_found)

        # /export
        message = fake_message(ADMIN_ID, "/export")
        await cmd_export(message, repo)
        report.check(
            "EXPORT_TEXT",
            last_answer(message)
            == messages.admin.export_done.format(path=settings.excel_path),
        )
        workbook = load_workbook(settings.excel_path)
        worksheet = workbook[SHEET_NAME]
        report.check("EXPORT_SHEET_OK", SHEET_NAME in workbook.sheetnames)
        applications = await repo.get_all()
        report.check("EXPORT_MATCHES_DB", worksheet.max_row == len(applications) + 1)

    # фильтр админ-роутера (IsAdmin как root-фильтр)
    admin_ok, _ = await router.message.check_root_filters(fake_message(ADMIN_ID, "/list"))
    other_ok, _ = await router.message.check_root_filters(
        fake_message(ADMIN_ID + 1, "/list")
    )
    report.check("ROOT_FILTER_ADMIN", admin_ok is True)
    report.check("ROOT_FILTER_OTHER", other_ok is False)

    cleanup_files(CHECK_EXCEL)
    report.finish()


asyncio.run(main())
