"""Сервис создания заявки: валидация -> public_id -> запись в БД."""
import asyncio
from datetime import datetime, timezone
from typing import Any

from src.integrations.excel import append_application_async
from src.repositories.base import ApplicationRepository, PublicIdConflictError
from src.repositories.models import Application
from src.utils.logger import logger
from src.utils.validators import ApplicationData

# Апдейты aiogram обрабатываются параллельно (Dispatcher.handle_as_tasks=True),
# поэтому «прочитать максимальный номер -> вставить» без синхронизации даёт
# одинаковый public_id у двух заявок. Лок сериализует выдачу номера и вставку
# в пределах процесса (деплой — один контейнер, см. docker-compose.yml).
_PUBLIC_ID_LOCK: asyncio.Lock | None = None

# Сколько раз пробовать снова, если public_id успел занять другой процесс.
PUBLIC_ID_ATTEMPTS = 3


def _public_id_lock() -> asyncio.Lock:
    """Вернуть общий лок выдачи public_id (создаётся лениво, вне event loop)."""
    global _PUBLIC_ID_LOCK
    if _PUBLIC_ID_LOCK is None:
        _PUBLIC_ID_LOCK = asyncio.Lock()
    return _PUBLIC_ID_LOCK


async def create_application(
    repo: ApplicationRepository,
    raw: dict[str, Any],
    *,
    tg_user_id: int,
    tg_username: str | None,
) -> Application:
    """Проверить анкету, сгенерировать public_id и сохранить заявку."""
    form = ApplicationData.model_validate(raw)

    async with _public_id_lock():
        application = await _create_unique(
            repo, form, tg_user_id=tg_user_id, tg_username=tg_username
        )

    logger.info(
        "Заявка создана: id={} public_id={} user_id={}",
        application.id,
        application.public_id,
        tg_user_id,
    )

    # Excel — необязательный дубль: его сбой не должен терять заявку из БД.
    # openpyxl блокирующий, поэтому запись уходит в поток (integrations/excel.py).
    try:
        await append_application_async(application)
    except Exception:
        logger.exception(
            "Excel не обновлён (заявка сохранена в БД): public_id={}",
            application.public_id,
        )

    return application


async def _create_unique(
    repo: ApplicationRepository,
    form: ApplicationData,
    *,
    tg_user_id: int,
    tg_username: str | None,
) -> Application:
    """Вставить заявку; если public_id занят — пересчитать номер и повторить."""
    for attempt in range(1, PUBLIC_ID_ATTEMPTS + 1):
        public_id = await _generate_public_id(repo)
        try:
            return await repo.create(
                public_id=public_id,
                tg_user_id=tg_user_id,
                tg_username=tg_username,
                name=form.name,
                contact=form.contact,
                description=form.description,
                tech_spec=form.tech_spec,
                budget=form.budget,
                deadline=form.deadline,
                extra=form.extra,
            )
        except PublicIdConflictError:
            logger.warning(
                "public_id={} занят (попытка {}/{}), пересчитываю номер",
                public_id,
                attempt,
                PUBLIC_ID_ATTEMPTS,
            )

    raise RuntimeError(
        f"could not allocate a unique public_id in {PUBLIC_ID_ATTEMPTS} attempts"
    )


async def _generate_public_id(repo: ApplicationRepository) -> str:
    """Сгенерировать public_id вида YYYYMMDD-NNN (сквозной номер за день)."""
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    public_ids = await repo.get_public_ids(f"{today}-")

    numbers = [
        int(public_id.split("-")[-1])
        for public_id in public_ids
        if public_id.split("-")[-1].isdigit()
    ]
    next_number = max(numbers, default=0) + 1
    logger.info("Новый public_id: {}-{:03d}", today, next_number)
    return f"{today}-{next_number:03d}"
