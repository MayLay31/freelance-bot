"""Выгрузка заявок в Excel (openpyxl) — человекочитаемый дубль БД."""
import asyncio
from collections.abc import Sequence
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from config.settings import settings
from src.repositories.models import Application
from src.utils.logger import logger

# Лист, колонки (как в БД + человекочитаемая дата) и формат даты
SHEET_NAME = "Заявки"
HEADERS = [
    "ID",
    "Номер заявки",
    "Создана (UTC)",
    "TG ID",
    "TG username",
    "Имя",
    "Контакт",
    "Задача",
    "ТЗ",
    "Бюджет",
    "Срок",
    "Дополнительно",
    "Статус",
]
FIELDS = [
    "id",
    "public_id",
    "created_at",
    "tg_user_id",
    "tg_username",
    "name",
    "contact",
    "description",
    "tech_spec",
    "budget",
    "deadline",
    "extra",
    "status",
]
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# openpyxl — блокирующая библиотека: работу с файлом уводим в поток, а сами
# записи сериализуем локом, чтобы два потока не перетирали один .xlsx.
_WRITE_LOCK: asyncio.Lock | None = None


def _write_lock() -> asyncio.Lock:
    """Вернуть общий лок записи Excel (создаётся лениво, вне event loop)."""
    global _WRITE_LOCK
    if _WRITE_LOCK is None:
        _WRITE_LOCK = asyncio.Lock()
    return _WRITE_LOCK


def _row_values(application: Application) -> list[str | int]:
    """Собрать значения строки: дата — человекочитаемо, None — пустая ячейка."""
    values: list[str | int] = []
    for field in FIELDS:
        value = getattr(application, field)
        if field == "created_at" and value is not None:
            value = value.strftime(DATE_FORMAT)
        values.append("" if value is None else value)
    return values


def _write_headers(worksheet: Worksheet) -> None:
    """Записать строку заголовков жирным шрифтом."""
    worksheet.append(HEADERS)
    for cell in worksheet[1]:
        cell.font = Font(bold=True)


def _open_or_create(path: Path) -> tuple[Workbook, Worksheet]:
    """Открыть книгу и лист «Заявки», создав их с заголовками при необходимости."""
    if path.exists():
        workbook = load_workbook(path)
        if SHEET_NAME in workbook.sheetnames:
            return workbook, workbook[SHEET_NAME]
        worksheet = workbook.create_sheet(SHEET_NAME)
    else:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = SHEET_NAME

    _write_headers(worksheet)
    return workbook, worksheet


def write_all(applications: Sequence[Application], path: Path | None = None) -> None:
    """Полностью пересобрать Excel из списка заявок (для /export)."""
    target = path or settings.excel_path
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = SHEET_NAME
    _write_headers(worksheet)
    for application in applications:
        worksheet.append(_row_values(application))
    workbook.save(target)
    logger.info("Excel пересобран: {} ({} заявок)", target, len(applications))


def append_application(application: Application, path: Path | None = None) -> None:
    """Дописать заявку строкой в Excel (файл создаётся автоматически)."""
    target = path or settings.excel_path
    workbook, worksheet = _open_or_create(target)
    worksheet.append(_row_values(application))
    workbook.save(target)
    logger.info("Excel обновлён: {} (public_id={})", target, application.public_id)


async def append_application_async(
    application: Application, path: Path | None = None
) -> None:
    """Дописать заявку, не блокируя event loop (openpyxl работает в потоке)."""
    async with _write_lock():
        await asyncio.to_thread(append_application, application, path)


async def write_all_async(
    applications: Sequence[Application], path: Path | None = None
) -> None:
    """Пересобрать Excel, не блокируя event loop (openpyxl работает в потоке)."""
    async with _write_lock():
        await asyncio.to_thread(write_all, applications, path)
