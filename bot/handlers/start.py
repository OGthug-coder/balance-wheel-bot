from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from bot.database.queries import get_or_create_user, update_user_settings
from bot.keyboards.inline import timezone_keyboard, time_keyboard, start_checkin_keyboard
from bot.utils.helpers import validate_time

router = Router()


class OnboardingStates(StatesGroup):
    choosing_timezone = State()
    choosing_time = State()
    custom_timezone = State()
    custom_time = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await get_or_create_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
    )
    await message.answer(
        "👋 Привет! Я бот <b>«Колесо Баланса»</b>.\n\n"
        "Каждый день я буду задавать тебе 8 вопросов по ключевым сферам жизни "
        "и рисовать твоё колесо баланса.\n\n"
        "Давай настроим время! Выбери свой часовой пояс:",
        parse_mode="HTML",
        reply_markup=timezone_keyboard(),
    )
    await state.set_state(OnboardingStates.choosing_timezone)


@router.callback_query(OnboardingStates.choosing_timezone, F.data.startswith("tz:"))
async def on_timezone(callback: CallbackQuery, state: FSMContext):
    tz = callback.data.split(":", 1)[1]
    if tz == "other":
        await callback.message.edit_text(
            "Введи свой часовой пояс (например: <code>Asia/Tokyo</code>, <code>US/Eastern</code>):",
            parse_mode="HTML",
        )
        await state.set_state(OnboardingStates.custom_timezone)
        await callback.answer()
        return

    await state.update_data(timezone=tz)
    await update_user_settings(callback.from_user.id, timezone=tz)
    await callback.message.edit_text(
        "⏰ Отлично! Теперь выбери время для ежедневного напоминания:",
        reply_markup=time_keyboard(),
    )
    await state.set_state(OnboardingStates.choosing_time)
    await callback.answer()


@router.message(OnboardingStates.custom_timezone)
async def on_custom_timezone(message: Message, state: FSMContext):
    import pytz
    tz = message.text.strip()
    if tz not in pytz.all_timezones:
        await message.answer(
            "❌ Неизвестный часовой пояс. Попробуй ещё раз.\n"
            "Примеры: <code>Europe/Moscow</code>, <code>Asia/Tokyo</code>",
            parse_mode="HTML",
        )
        return
    await state.update_data(timezone=tz)
    await update_user_settings(message.from_user.id, timezone=tz)
    await message.answer(
        "⏰ Отлично! Теперь выбери время для ежедневного напоминания:",
        reply_markup=time_keyboard(),
    )
    await state.set_state(OnboardingStates.choosing_time)


@router.callback_query(OnboardingStates.choosing_time, F.data.startswith("time:"))
async def on_time(callback: CallbackQuery, state: FSMContext):
    t = callback.data.split(":", 1)[1]
    if t == "other":
        await callback.message.edit_text(
            "Введи время в формате ЧЧ:ММ (например: <code>20:30</code>):",
            parse_mode="HTML",
        )
        await state.set_state(OnboardingStates.custom_time)
        await callback.answer()
        return

    await _finish_onboarding(callback, state, t)


@router.message(OnboardingStates.custom_time)
async def on_custom_time(message: Message, state: FSMContext):
    t = message.text.strip()
    if not validate_time(t):
        await message.answer("❌ Неверный формат. Введи время как ЧЧ:ММ (например: 20:30)")
        return

    await update_user_settings(message.from_user.id, reminder_time=t)
    data = await state.get_data()
    tz = data.get("timezone", "Europe/Moscow")

    # Schedule reminder
    from bot.services.scheduler import schedule_user_reminder
    await schedule_user_reminder(message.from_user.id, t, tz)

    await message.answer(
        f"✅ Готово! Буду писать тебе каждый день в <b>{t}</b>.\n\n"
        "Хочешь заполнить первое колесо прямо сейчас?",
        parse_mode="HTML",
        reply_markup=start_checkin_keyboard(),
    )
    await state.clear()


async def _finish_onboarding(callback: CallbackQuery, state: FSMContext, t: str):
    await update_user_settings(callback.from_user.id, reminder_time=t)
    data = await state.get_data()
    tz = data.get("timezone", "Europe/Moscow")

    from bot.services.scheduler import schedule_user_reminder
    await schedule_user_reminder(callback.from_user.id, t, tz)

    await callback.message.edit_text(
        f"✅ Готово! Буду писать тебе каждый день в <b>{t}</b>.\n\n"
        "Хочешь заполнить первое колесо прямо сейчас?",
        parse_mode="HTML",
        reply_markup=start_checkin_keyboard(),
    )
    await state.clear()
    await callback.answer()
