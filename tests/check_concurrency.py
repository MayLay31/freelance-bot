"""Проверка гонки при выдаче public_id (параллельные заявки).

Запуск:     python -m tests.check_concurrency
Результат:  tests/_result_concurrency.txt (+ stdout)

Воспроизводит условие, которое ломало нумерацию: aiogram обрабатывает апдейты
параллельно (Dispatcher.handle_as_tasks=True), поэтому две заявки могли
прочитать один и тот же максимальный номер и получить одинаковый public_id.
Работаем на временных БД/Excel (data/_check.*).
"""
import asyncio
import os
from pathlib import Path

# Путь Excel задаём ДО импорта config.settings
os.environ["EXCEL_PATH"] = "data/_check.xlsx"

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from src.repositories.base import PublicIdConflictError  # noqa: E402
from src.repositories.models import Base  # noqa: E402
from src.repositories.sqlite import SQLiteApplicationRepository  # noqa: E402
from src.services.application import create_application  # noqa: E402
from tests.common import ResultReport, cleanup_files  # noqa: E402

CHECK_DB = "data/_check_concurrency.db"
CHECK_EXCEL = "data/_check.xlsx"
PARALLEL = 10

RAW = {
    "name": "Иван Тестов",
    "contact": "@ivan",
    "description": "Нужен бот для заявок",
    "tech_spec": None,
    "budget": "1000",
    "deadline": None,
    "extra": None,
}


async def main() -> None:
    report = ResultReport("concurrency")
    cleanup_files(CHECK_DB, CHECK_EXCEL)

    engine = create_async_engine(f"sqlite+aiosqlite:///{Path(CHECK_DB).as_posix()}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def submit(user_id: int) -> str:
        """Одна заявка в своей сессии — как отдельный апдейт в боте."""
        async with factory() as session:
            repo = SQLiteApplicationRepository(session)
            application = await create_application(
                repo, RAW, tg_user_id=user_id, tg_username=f"user{user_id}"
            )
            return application.public_id

    # 1) Параллельные заявки не должны получить одинаковый public_id
    public_ids = await asyncio.gather(
        *(submit(user_id) for user_id in range(100, 100 + PARALLEL))
    )
    report.check("ALL_SUBMITS_SUCCEEDED", len(public_ids) == PARALLEL)
    report.check("NO_DUPLICATE_PUBLIC_IDS", len(set(public_ids)) == PARALLEL)

    async with factory() as session:
        repo = SQLiteApplicationRepository(session)
        stored = await repo.get_all()
    report.check("ALL_STORED_IN_DB", len(stored) == PARALLEL)
    report.check(
        "DB_IDS_MATCH", sorted(app.public_id for app in stored) == sorted(public_ids)
    )

    # 2) Прямой конфликт public_id -> доменная ошибка, сессия остаётся рабочей
    async with factory() as session:
        repo = SQLiteApplicationRepository(session)
        try:
            await repo.create(
                public_id=public_ids[0],
                tg_user_id=999,
                name="Дубль",
                contact="@dup",
                description="Проверка конфликта public_id",
            )
            report.check("CONFLICT_RAISED", False)
        except PublicIdConflictError:
            report.check("CONFLICT_RAISED", True)

        fresh = await repo.create(
            public_id="20990101-999",
            tg_user_id=1000,
            name="После отката",
            contact="@after",
            description="Сессия жива после конфликта",
        )
        report.check("SESSION_USABLE_AFTER_CONFLICT", fresh.id is not None)

    await engine.dispose()
    cleanup_files(CHECK_DB, CHECK_EXCEL)
    report.finish()


asyncio.run(main())
