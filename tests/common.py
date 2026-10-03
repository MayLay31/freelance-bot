"""Переиспользуемые хелперы для ручных проверок этапов (см. tests/README.md).

Терминал в этом окружении капризен, поэтому результат проверок удобно
складывать в файл (ResultReport) и читать его.
"""
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def fake_bot() -> MagicMock:
    """Фейковый Bot: send_message — AsyncMock."""
    bot = MagicMock()
    bot.send_message = AsyncMock()
    return bot


def fake_message(user_id: int, text: str, bot: MagicMock | None = None) -> MagicMock:
    """Фейковое сообщение: from_user, text, bot и async-метод answer."""
    message = MagicMock()
    message.from_user = MagicMock()
    message.from_user.id = user_id
    message.from_user.username = "client_test"
    message.text = text
    message.bot = bot or fake_bot()
    message.answer = AsyncMock()
    return message


def last_answer(message: MagicMock) -> str:
    """Текст последнего message.answer(...)."""
    return message.answer.call_args.args[0]


def new_fsm_context(user_id: int) -> FSMContext:
    """FSM-контекст в памяти для одного пользователя."""
    return FSMContext(
        storage=MemoryStorage(),
        key=StorageKey(bot_id=1, chat_id=1, user_id=user_id),
    )


@asynccontextmanager
async def temp_repository(path: str = "data/_check.db"):
    """Временная SQLite-БД со схемой; отдаёт репозиторий заявок."""
    # Импорт внутри: скрипт должен успеть выставить переменные окружения
    from src.repositories.models import Base
    from src.repositories.sqlite import SQLiteApplicationRepository

    db_file = Path(path)
    db_file.unlink(missing_ok=True)
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            yield SQLiteApplicationRepository(session)
    finally:
        await engine.dispose()
        db_file.unlink(missing_ok=True)


async def fill_form(
    bot: MagicMock, state: FSMContext, user_id: int, **answers
) -> MagicMock:
    """Пройти анкету (кнопка -> 7 шагов); вернуть сообщение «Отправить»."""
    from config.settings import messages
    from src.handlers import client

    data = {
        "name": "Иван Тестов",
        "contact": "@ivan",
        "description": "Нужен бот для заявок",
        "tech_spec": "нет",
        "budget": "1000",
        "deadline": "неделя",
        "extra": "нет",
        **answers,
    }

    await client.start_form(
        fake_message(user_id, messages.start.buttons.apply, bot), state
    )
    await client.process_name(fake_message(user_id, data["name"], bot), state)
    await client.process_contact(fake_message(user_id, data["contact"], bot), state)
    await client.process_description(
        fake_message(user_id, data["description"], bot), state
    )
    await client.process_tech_spec(fake_message(user_id, data["tech_spec"], bot), state)
    await client.process_budget(fake_message(user_id, data["budget"], bot), state)
    await client.process_deadline(fake_message(user_id, data["deadline"], bot), state)
    await client.process_extra(fake_message(user_id, data["extra"], bot), state)

    return fake_message(user_id, messages.form.submit, bot)


def cleanup_files(*paths: str | Path) -> None:
    """Удалить временные файлы проверки, если остались."""
    for path in paths:
        Path(path).unlink(missing_ok=True)


class ResultReport:
    """Копит строки проверок, печатает их и пишет в tests/_result_<имя>.txt."""

    def __init__(self, name: str) -> None:
        self._lines: list[str] = []
        self._target = Path("tests") / f"_result_{name}.txt"

    def check(self, label: str, value: object) -> None:
        """Добавить строку результата."""
        self._lines.append(f"{label}: {value}")

    def finish(self) -> None:
        """Записать результат в файл и вывести в stdout."""
        text = "\n".join(self._lines) + "\n"
        self._target.write_text(text, encoding="utf-8")
        print(text, end="")
