"""Абстрактный интерфейс репозитория заявок.

Слой services общается с хранилищем только через этот интерфейс и не знает,
какая СУБД под ним. Реализация для SQLite — в `sqlite.py`,
для PostgreSQL появится отдельным классом (смена — одна строка в фабрике).
"""
from abc import ABC, abstractmethod
from collections.abc import Sequence

from src.repositories.models import Application


class PublicIdConflictError(Exception):
    """public_id уже занят: гонка при выдаче номера, заявку нужно пересоздать."""

    def __init__(self, public_id: str) -> None:
        """Запомнить конфликтный идентификатор для логов и повтора."""
        super().__init__(f"public_id already exists: {public_id}")
        self.public_id = public_id


class ApplicationRepository(ABC):
    """Контракт работы с заявками в хранилище."""

    @abstractmethod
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
        """Создать заявку и вернуть сохранённую запись."""

    @abstractmethod
    async def get_by_id(self, application_id: int) -> Application | None:
        """Вернуть заявку по внутреннему id или None, если её нет."""

    @abstractmethod
    async def get_by_public_id(self, public_id: str) -> Application | None:
        """Вернуть заявку по public_id или None, если её нет."""

    @abstractmethod
    async def get_public_ids(self, prefix: str) -> Sequence[str]:
        """Вернуть public_id, начинающиеся с prefix (для выдачи нового номера)."""

    @abstractmethod
    async def list(
        self, limit: int = 10, offset: int = 0
    ) -> Sequence[Application]:
        """Вернуть страницу заявок: новые — первыми."""

    @abstractmethod
    async def update_status(
        self, application_id: int, status: str
    ) -> Application | None:
        """Сменить статус заявки и вернуть её; None — если заявки нет."""

    @abstractmethod
    async def get_all(self) -> Sequence[Application]:
        """Вернуть все заявки (нужно для полной выгрузки в Excel)."""
