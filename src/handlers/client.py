"""Хендлеры анкеты клиента (FSM)."""
from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import Message
from pydantic import BaseModel, ValidationError

from config.settings import messages
from src.keyboards.client import cancel_keyboard, confirm_keyboard
from src.keyboards.common import main_menu
from src.repositories.base import ApplicationRepository
from src.services.application import create_application
from src.services.notifier import notify_new_application
from src.states.application import ApplicationForm
from src.utils.logger import logger
from src.utils.validators import (
    EMPTY_MARKERS,
    BudgetSchema,
    ContactSchema,
    DeadlineSchema,
    DescriptionSchema,
    ExtraSchema,
    NameSchema,
    TechSpecSchema,
)

router = Router(name="client")


def _error_text(exc: ValidationError) -> str:
    """Подобрать текст ошибки по типу нарушения (из messages.yaml)."""
    if any(error["type"] == "string_too_long" for error in exc.errors()):
        return messages.errors.too_long
    return messages.errors.invalid


async def _read_answer(
    message: Message, schema: type[BaseModel], *, optional: bool
) -> tuple[bool, str | None]:
    """Прочитать и провалидировать ответ шага. Вернуть (успех, значение)."""
    text = (message.text or "").strip()
    if optional and text.lower() in EMPTY_MARKERS:
        return True, None
    try:
        value = schema(value=text).value
    except ValidationError as exc:
        await message.answer(_error_text(exc))
        return False, None
    if optional and not value:
        value = None
    return True, value


async def _step(
    message: Message,
    state: FSMContext,
    *,
    schema: type[BaseModel],
    key: str,
    next_state: State,
    next_question: str,
    optional: bool = False,
) -> None:
    """Провалидировать ответ, сохранить его и задать следующий вопрос."""
    ok, value = await _read_answer(message, schema, optional=optional)
    if not ok:
        return
    await state.update_data(**{key: value})
    await state.set_state(next_state)
    await message.answer(next_question, reply_markup=cancel_keyboard())


async def _ask_confirmation(message: Message, state: FSMContext) -> None:
    """Показать собранную заявку и кнопки подтверждения."""
    data = await state.get_data()
    text = messages.form.confirm.format(
        name=data.get("name", ""),
        contact=data.get("contact", ""),
        description=data.get("description", ""),
        tech_spec=data.get("tech_spec") or messages.form.empty,
        budget=data.get("budget") or messages.form.empty,
        deadline=data.get("deadline") or messages.form.empty,
        extra=data.get("extra") or messages.form.empty,
    )
    await state.set_state(ApplicationForm.confirm)
    await message.answer(text, reply_markup=confirm_keyboard())


@router.message(F.text == messages.start.buttons.apply)
async def start_form(message: Message, state: FSMContext) -> None:
    """Начать анкету по кнопке «Оставить заявку»."""
    logger.info("Старт анкеты: user_id={}", message.from_user.id)
    await state.clear()
    await state.set_state(ApplicationForm.name)
    await message.answer(messages.form.ask_name, reply_markup=cancel_keyboard())


@router.message(StateFilter(ApplicationForm), F.text == messages.form.cancel)
async def process_cancel(message: Message, state: FSMContext) -> None:
    """Отмена анкеты на любом шаге."""
    logger.info("Анкета отменена: user_id={}", message.from_user.id)
    await state.clear()
    await message.answer(messages.form.cancelled, reply_markup=main_menu())


@router.message(StateFilter(ApplicationForm.confirm), F.text == messages.form.submit)
async def process_submit(
    message: Message, state: FSMContext, repo: ApplicationRepository
) -> None:
    """Подтверждение: создать заявку через сервис."""
    data = await state.get_data()
    try:
        application = await create_application(
            repo,
            data,
            tg_user_id=message.from_user.id,
            tg_username=message.from_user.username,
        )
    except ValidationError as exc:
        logger.warning("Анкета не прошла финальную валидацию: {}", exc)
        await message.answer(messages.errors.invalid)
        return

    await state.clear()
    await message.answer(messages.form.thanks, reply_markup=main_menu())
    await notify_new_application(message.bot, application)
    logger.info("Анкета завершена: user_id={} public_id={}", message.from_user.id, application.public_id)


@router.message(StateFilter(ApplicationForm.name))
async def process_name(message: Message, state: FSMContext) -> None:
    """Шаг «имя»."""
    await _step(
        message, state,
        schema=NameSchema, key="name",
        next_state=ApplicationForm.contact, next_question=messages.form.ask_contact,
    )


@router.message(StateFilter(ApplicationForm.contact))
async def process_contact(message: Message, state: FSMContext) -> None:
    """Шаг «контакт»."""
    await _step(
        message, state,
        schema=ContactSchema, key="contact",
        next_state=ApplicationForm.description,
        next_question=messages.form.ask_description,
    )


@router.message(StateFilter(ApplicationForm.description))
async def process_description(message: Message, state: FSMContext) -> None:
    """Шаг «описание задачи»."""
    await _step(
        message, state,
        schema=DescriptionSchema, key="description",
        next_state=ApplicationForm.tech_spec, next_question=messages.form.ask_tech_spec,
    )


@router.message(StateFilter(ApplicationForm.tech_spec))
async def process_tech_spec(message: Message, state: FSMContext) -> None:
    """Шаг «ТЗ» (можно пропустить)."""
    await _step(
        message, state,
        schema=TechSpecSchema, key="tech_spec",
        next_state=ApplicationForm.budget, next_question=messages.form.ask_budget,
        optional=True,
    )


@router.message(StateFilter(ApplicationForm.budget))
async def process_budget(message: Message, state: FSMContext) -> None:
    """Шаг «бюджет»."""
    await _step(
        message, state,
        schema=BudgetSchema, key="budget",
        next_state=ApplicationForm.deadline, next_question=messages.form.ask_deadline,
        optional=True,
    )


@router.message(StateFilter(ApplicationForm.deadline))
async def process_deadline(message: Message, state: FSMContext) -> None:
    """Шаг «срок»."""
    await _step(
        message, state,
        schema=DeadlineSchema, key="deadline",
        next_state=ApplicationForm.extra, next_question=messages.form.ask_extra,
        optional=True,
    )


@router.message(StateFilter(ApplicationForm.extra))
async def process_extra(message: Message, state: FSMContext) -> None:
    """Шаг «доп. поле» (можно пропустить) -> подтверждение."""
    ok, value = await _read_answer(message, ExtraSchema, optional=True)
    if not ok:
        return
    await state.update_data(extra=value)
    await _ask_confirmation(message, state)
