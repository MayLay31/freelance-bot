"""FSM-состояния анкеты клиента."""
from aiogram.fsm.state import State, StatesGroup


class ApplicationForm(StatesGroup):
    """Пошаговые состояния анкеты (порядок = порядок вопросов)."""

    name = State()
    contact = State()
    description = State()
    tech_spec = State()
    budget = State()
    deadline = State()
    extra = State()
    confirm = State()
