from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from bot.database.queries import get_or_create_user, update_user_settings, get_user
from bot.keyboards.inline import timezone_keyboard, time_keyboard
from bot.utils.helpers import validate_time

router = Router()


class SettingsStates(StatesGroup):
    choosing_setting = State()
    changing_timezone = State()
    changing_time = State()
    custom_timezone = State()
    custom_time = State()


@router.message(Command("settings"))
async def cmd_settings(message: Message, state: FSMContext):
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    await message.answer(
        f"⚙️ <b>Настройки</b>\n\n"
        f"🕐 Время напоминания: <b>{user['reminder_time']}</b>\n"
        f"🌍 Часовой пояс: <b>{user['timezone']}</b>\n\n"
        "Что изменить?",
        parse_mode="HTML",
        reply_markup=_settings_keyboard(),
    )
    await state.set_state(SettingsStates.choosing_setting)


def _settings_keyboard():
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🕐 Время напоминания", callback_data="set:time")],
        [InlineKeyboardButton(text="🌍 Часовой пояс", callback_data="set:tz")],
    ])


@router.callback_query(SettingsStates.choosing_setting, F.data == "set:time")
async def on_change_time(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "Выбери новое время напоминания:",
        reply_markup=time_keyboard(),
    )
    await state.set_state(SettingsStates.changing_time)
    await callback.answer()


@router.callback_query(SettingsStates.choosing_setting, F.data == "set:tz")
async def on_change_tz(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "Выбери часовой пояс:",
        reply_markup=timezone_keyboard(),
    )
    await state.set_state(SettingsStates.changing_timezone)
    await callback.answer()


@router.callback_query(SettingsStates.changing_time, F.data.startswith("time:"))
async def on_new_time(callback: CallbackQuery, state: FSMContext):
    t = callback.data.split(":", 1)[1]
    if t == "other":
        await callback.message.edit_text("Введи время в формате ЧЧ:ММ:")
        await state.set_state(SettingsStates.custom_time)
        await callback.answer()
        return

    await _apply_time(callback, state, t)


@router.message(SettingsStates.custom_time)
async def on_custom_time(message: Message, state: FSMContext):
    t = message.text.strip()
    if not validate_time(t):
        await message.answer("❌ Неверный формат. Введи как ЧЧ:ММ")
        return
    await update_user_settings(message.from_user.id, reminder_time=t)
    user = await get_user(message.from_user.id)

    from bot.services.scheduler import schedule_user_reminder
    await schedule_user_reminder(message.from_user.id, t, user["timezone"])

    await message.answer(f"✅ Время напоминания изменено на <b>{t}</b>", parse_mode="HTML")
    await state.clear()


async def _apply_time(callback: CallbackQuery, state: FSMContext, t: str):
    await update_user_settings(callback.from_user.id, reminder_time=t)
    user = await get_user(callback.from_user.id)

    from bot.services.scheduler import schedule_user_reminder
    await schedule_user_reminder(callback.from_user.id, t, user["timezone"])

    await callback.message.edit_text(
        f"✅ Время напоминания изменено на <b>{t}</b>", parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()


@router.callback_query(SettingsStates.changing_timezone, F.data.startswith("tz:"))
async def on_new_tz(callback: CallbackQuery, state: FSMContext):
    tz = callback.data.split(":", 1)[1]
    if tz == "other":
        await callback.message.edit_text(
            "Введи часовой пояс (например: <code>Asia/Tokyo</code>):", parse_mode="HTML"
        )
        await state.set_state(SettingsStates.custom_timezone)
        await callback.answer()
        return

    await update_user_settings(callback.from_user.id, timezone=tz)
    user = await get_user(callback.from_user.id)

    from bot.services.scheduler import schedule_user_reminder
    await schedule_user_reminder(callback.from_user.id, user["reminder_time"], tz)

    await callback.message.edit_text(
        f"✅ Часовой пояс изменён на <b>{tz}</b>", parse_mode="HTML"
    )
    await state.clear()
    await callback.answer()


@router.message(SettingsStates.custom_timezone)
async def on_custom_tz(message: Message, state: FSMContext):
    import pytz
    tz = message.text.strip()
    if tz not in pytz.all_timezones:
        await message.answer("❌ Неизвестный часовой пояс. Попробуй ещё.")
        return
    await update_user_settings(message.from_user.id, timezone=tz)
    user = await get_user(message.from_user.id)

    from bot.services.scheduler import schedule_user_reminder
    await schedule_user_reminder(message.from_user.id, user["reminder_time"], tz)

    await message.answer(f"✅ Часовой пояс изменён на <b>{tz}</b>", parse_mode="HTML")
    await state.clear()
