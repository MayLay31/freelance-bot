"""Сервис создания заявки: валидация -> public_id -> запись в БД."""
from datetime import datetime, timezone
from typing import Any

from src.integrations.excel import append_application
from src.repositories.base import ApplicationRepository
from src.repositories.models import Application
from src.utils.logger import logger
from src.utils.validators import ApplicationData


async def create_application(
    repo: ApplicationRepository,
    raw: dict[str, Any],
    *,
    tg_user_id: int,
    tg_username: str | None,
) -> Application:
    """Проверить анкету, сгенерировать public_id и сохранить заявку."""
    form = ApplicationData.model_validate(raw)
    public_id = await _generate_public_id(repo)

    application = await repo.create(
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
    logger.info(
        "Заявка создана: id={} public_id={} user_id={}",
        application.id,
        public_id,
        tg_user_id,
    )

    # Excel — необязательный дубль: его сбой не должен терять заявку из БД
    try:
        append_application(application)
    except Exception:
        logger.exception(
            "Excel не обновлён (заявка сохранена в БД): public_id={}",
            application.public_id,
        )

    return application


async def _generate_public_id(repo: ApplicationRepository) -> str:
    """Сгенерировать public_id вида YYYYMMDD-NNN (сквозной номер за день)."""
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    applications = await repo.get_all()

    numbers = [
        int(app.public_id.split("-")[-1])
        for app in applications
        if app.public_id.startswith(f"{today}-")
        and app.public_id.split("-")[-1].isdigit()
    ]
    next_number = max(numbers, default=0) + 1
    logger.info("Новый public_id: {}-{:03d}", today, next_number)
    return f"{today}-{next_number:03d}"
