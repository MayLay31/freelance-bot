"""SQLAlchemy-модель заявки (слой repositories)."""
from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Index, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Базовый декларативный класс для всех моделей проекта."""


def _utcnow() -> datetime:
    """Текущее время в UTC — значение по умолчанию для created_at."""
    return datetime.now(timezone.utc)


class Application(Base):
    """Заявка, которую клиент оставил через анкету в боте."""

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    public_id: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    tg_user_id: Mapped[int] = mapped_column(BigInteger)
    tg_username: Mapped[str | None] = mapped_column(Text, default=None)
    name: Mapped[str] = mapped_column(Text)
    contact: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    tech_spec: Mapped[str | None] = mapped_column(Text, default=None)
    budget: Mapped[str | None] = mapped_column(Text, default=None)
    deadline: Mapped[str | None] = mapped_column(Text, default=None)
    extra: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[str] = mapped_column(Text, default="new")

    __table_args__ = (
        Index("ix_applications_tg_user_id", "tg_user_id"),
        Index("ix_applications_status", "status"),
        Index("ix_applications_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        """Краткое представление для логов и отладки."""
        return (
            f"Application(id={self.id}, public_id={self.public_id!r}, "
            f"status={self.status!r})"
        )
