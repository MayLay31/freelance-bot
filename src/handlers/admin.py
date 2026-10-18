"""Админские команды: /list, /view, /status, /export."""
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from config.settings import messages, settings
from src.filters.admin import IsAdmin
from src.integrations.excel import write_all_async
from src.repositories.base import ApplicationRepository
from src.repositories.models import Application
from src.services.notifier import format_application
from src.utils.logger import logger

# Статусы заявок (раздел 6.2 спеки)
VALID_STATUSES = ("new", "in_progress", "done", "rejected")

router = Router(name="admin")
# Весь админ-роутер доступен только владельцу
router.message.filter(IsAdmin())


async def _find_application(
    repo: ApplicationRepository, raw_id: str
) -> Application | None:
    """Найти заявку по внутреннему id или по public_id."""
    if raw_id.isdigit():
        application = await repo.get_by_id(int(raw_id))
        if application is not None:
            return application
    return await repo.get_by_public_id(raw_id)


def _brief(application: Application) -> str:
    """Строка краткого списка: public_id | имя | статус | дата."""
    return (
        f"{application.public_id} | {application.name} | "
        f"{application.status} | {application.created_at:%Y-%m-%d}"
    )


@router.message(Command("list"))
async def cmd_list(message: Message, repo: ApplicationRepository) -> None:
    """Показать последние заявки."""
    logger.info("Команда /list от admin_id={}", message.from_user.id)
    applications = await repo.list(limit=10)
    lines = [messages.admin.list_header, *(_brief(app) for app in applications)]
    await message.answer("\n".join(lines))


@router.message(Command("view"))
async def cmd_view(message: Message, repo: ApplicationRepository) -> None:
    """Показать полную заявку: /view <id или public_id>."""
    logger.info("Команда /view от admin_id={}", message.from_user.id)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(messages.errors.invalid)
        return

    application = await _find_application(repo, parts[1].strip())
    if application is None:
        await message.answer(messages.admin.not_found)
        return
    await message.answer(format_application(application))


@router.message(Command("status"))
async def cmd_status(message: Message, repo: ApplicationRepository) -> None:
    """Сменить статус заявки: /status <id или public_id> <status>."""
    logger.info("Команда /status от admin_id={}", message.from_user.id)
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(messages.errors.invalid)
        return

    new_status = parts[2].strip()
    if new_status not in VALID_STATUSES:
        await message.answer(messages.errors.invalid)
        return

    application = await _find_application(repo, parts[1].strip())
    if application is None:
        await message.answer(messages.admin.not_found)
        return

    updated = await repo.update_status(application.id, new_status)
    if updated is None:
        await message.answer(messages.admin.not_found)
        return
    await message.answer(
        messages.admin.status_changed.format(
            public_id=updated.public_id, status=updated.status
        )
    )


@router.message(Command("export"))
async def cmd_export(message: Message, repo: ApplicationRepository) -> None:
    """Пересобрать Excel из БД целиком."""
    logger.info("Команда /export от admin_id={}", message.from_user.id)
    applications = await repo.get_all()
    await write_all_async(applications)
    await message.answer(messages.admin.export_done.format(path=settings.excel_path))
