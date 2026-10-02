"""Pydantic-схемы для валидации полей анкеты клиента.

Лимиты взяты из раздела 8 PROJECT_SPEC.md. Схемы с полем `value` проверяют
один шаг FSM, `ApplicationData` — всю анкету целиком в сервисе создания.
"""
from pydantic import BaseModel, Field

# --- Лимиты полей (раздел 8 спеки) ---
NAME_MIN, NAME_MAX = 2, 100
CONTACT_MIN, CONTACT_MAX = 5, 200
DESCRIPTION_MIN, DESCRIPTION_MAX = 10, 4000
TECH_SPEC_MAX = 4000
BUDGET_MAX = 200
DEADLINE_MAX = 200
EXTRA_MAX = 1000

# Ответы, которыми клиент помечает опциональное поле как пустое
EMPTY_MARKERS = {"нет", "нечего", "пропустить", "-"}


class NameSchema(BaseModel):
    """Имя: 2-100 символов."""

    value: str = Field(min_length=NAME_MIN, max_length=NAME_MAX)


class ContactSchema(BaseModel):
    """Контакт: 5-200 символов, свободный формат."""

    value: str = Field(min_length=CONTACT_MIN, max_length=CONTACT_MAX)


class DescriptionSchema(BaseModel):
    """Описание задачи: 10-4000 символов."""

    value: str = Field(min_length=DESCRIPTION_MIN, max_length=DESCRIPTION_MAX)


class TechSpecSchema(BaseModel):
    """ТЗ текстом: до 4000 символов (может быть пусто)."""

    value: str = Field(max_length=TECH_SPEC_MAX)


class BudgetSchema(BaseModel):
    """Бюджет: свободный текст до 200 символов."""

    value: str = Field(max_length=BUDGET_MAX)


class DeadlineSchema(BaseModel):
    """Срок: свободный текст до 200 символов."""

    value: str = Field(max_length=DEADLINE_MAX)


class ExtraSchema(BaseModel):
    """Доп. поле: до 1000 символов (опционально)."""

    value: str = Field(max_length=EXTRA_MAX)


class ApplicationData(BaseModel):
    """Проверенная анкета целиком — вход для сервиса создания заявки."""

    name: str = Field(min_length=NAME_MIN, max_length=NAME_MAX)
    contact: str = Field(min_length=CONTACT_MIN, max_length=CONTACT_MAX)
    description: str = Field(min_length=DESCRIPTION_MIN, max_length=DESCRIPTION_MAX)
    tech_spec: str | None = Field(default=None, max_length=TECH_SPEC_MAX)
    budget: str | None = Field(default=None, max_length=BUDGET_MAX)
    deadline: str | None = Field(default=None, max_length=DEADLINE_MAX)
    extra: str | None = Field(default=None, max_length=EXTRA_MAX)
