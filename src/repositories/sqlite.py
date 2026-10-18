"""Реализация репозитория заявок на SQLAlchemy 2 (async) + SQLite."""
from collections.abc import Sequence
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config.settings import settings
from src.repositories.base import ApplicationRepository, PublicIdConflictError
from src.repositories.models import Application
from src.utils.logger import logger


def _build_url(db_path: Path) -> str:
    """Собрать async-URL подключения к SQLite из пути к файлу БД."""
    return f"sqlite+aiosqlite:///{db_path.as_posix()}"


# Async-движок. При переезде на Postgres меняется только эта строка.
engine = create_async_engine(_build_url(settings.db_path))

# expire_on_commit=False — объекты остаются доступны после commit,
# иначе обращение к полям в async-коде упадёт с MissingGreenlet.
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


class SQLiteApplicationRepository(ApplicationRepository):
    """Репозиторий заявок поверх одной async-сессии SQLAlchemy."""

    def __init__(self, session: AsyncSession) -> None:
        """Сохранить сессию, в рамках которой работает репозиторий."""
        self._session = session

    async def create(
        self,
        *,
        public_id: str,
        tg_user_id: int,
        name: str,
        contact: str,
        description: str,
        tg_username: str | None = None,
        tech_spec: str | None = None,
        budget: str | None = None,
        deadline: str | None = None,
        extra: str | None = None,
    ) -> Application:
        """Создать заявку, закоммитить и вернуть запись."""
        application = Application(
            public_id=public_id,
            tg_user_id=tg_user_id,
            tg_username=tg_username,
            name=name,
            contact=contact,
            description=description,
            tech_spec=tech_spec,
            budget=budget,
            deadline=deadline,
            extra=extra,
        )
        self._session.add(application)
        try:
            await self._session.commit()
        except IntegrityError as exc:
            # Откат обязателен: без него сессия останется в состоянии
            # «нужен rollback» и следующий запрос в этом же апдейте упадёт.
            await self._session.rollback()
            # Единственный unique-констрейнт в таблице — public_id.
            if "public_id" in str(exc.orig):
                raise PublicIdConflictError(public_id) from exc
            raise
        # DEBUG: бизнес-событие «заявка создана» со всеми деталями логирует
        # сервис (INFO); здесь — только низкоуровневый след записи в БД.
        logger.debug(
            "Заявка сохранена в БД: id={} public_id={}",
            application.id,
            application.public_id,
        )
        return application

    async def get_by_id(self, application_id: int) -> Application | None:
        """Вернуть заявку по внутреннему id."""
        application = await self._session.get(Application, application_id)
        logger.info(
            "Чтение заявки id={}: {}", application_id, "найдена" if application else "не найдена"
        )
        return application

    async def get_by_public_id(self, public_id: str) -> Application | None:
        """Вернуть заявку по публичному идентификатору."""
        stmt = select(Application).where(Application.public_id == public_id)
        result = await self._session.execute(stmt)
        application = result.scalar_one_or_none()
        logger.info(
            "Чтение заявки public_id={}: {}",
            public_id,
            "найдена" if application else "не найдена",
        )
        return application

    async def get_public_ids(self, prefix: str) -> Sequence[str]:
        """Вернуть public_id, начинающиеся с prefix (без чтения целых строк)."""
        stmt = select(Application.public_id).where(
            Application.public_id.startswith(prefix)
        )
        result = await self._session.execute(stmt)
        public_ids = list(result.scalars().all())
        logger.info("Номера заявок по префиксу {}: {} шт.", prefix, len(public_ids))
        return public_ids

    async def list(self, limit: int = 10, offset: int = 0) -> Sequence[Application]:
        """Вернуть страницу заявок, новые — первыми."""
        stmt = (
            select(Application)
            .order_by(Application.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        applications = list(result.scalars().all())
        logger.info(
            "Список заявок: limit={} offset={} -> {} шт.",
            limit,
            offset,
            len(applications),
        )
        return applications

    async def update_status(
        self, application_id: int, status: str
    ) -> Application | None:
        """Сменить статус заявки и вернуть её."""
        application = await self._session.get(Application, application_id)
        if application is None:
            logger.info("Смена статуса: заявка id={} не найдена", application_id)
            return None
        application.status = status
        await self._session.commit()
        logger.info("Статус заявки id={} изменён на {}", application_id, status)
        return application

    async def get_all(self) -> Sequence[Application]:
        """Вернуть все заявки, новые — первыми."""
        stmt = select(Application).order_by(Application.created_at.desc())
        result = await self._session.execute(stmt)
        applications = list(result.scalars().all())
        logger.info("Полная выгрузка заявок: {} шт.", len(applications))
        return applications
