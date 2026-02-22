import asyncio
from datetime import date

from aiogram import Router, F, Bot
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext

from bot.config import SPHERE_KEYS
from bot.database.queries import (
    get_or_create_user, get_or_create_entry, update_entry_sphere,
    complete_entry, get_custom_categories, save_custom_entry,
    get_entry_by_date, get_custom_entries, get_streak,
)
from bot.keyboards.inline import scale_keyboard
from bot.services.survey import SurveyStates, get_survey_steps
from bot.utils.helpers import today_in_tz, format_date_ru

router = Router()


async def _start_survey(message_or_callback, state: FSMContext, bot: Bot):
    """Initialize and start the survey flow."""
    if isinstance(message_or_callback, CallbackQuery):
        user_tg = message_or_callback.from_user
        send = message_or_callback.message.answer
    else:
        user_tg = message_or_callback.from_user
        send = message_or_callback.answer

    user = await get_or_create_user(user_tg.id, user_tg.username, user_tg.first_name)
    user_date = today_in_tz(user["timezone"])
    entry = await get_or_create_entry(user["id"], user_date)
    custom_cats = await get_custom_categories(user["id"])
    steps = await get_survey_steps(custom_cats)

    await state.update_data(
        entry_id=entry["id"],
        user_id=user["id"],
        user_date=user_date.isoformat(),
        timezone=user["timezone"],
        steps=[s for s in steps],
        current_step=0,
    )

    step = steps[0]
    await send(
        f"{step['emoji']} <b>{step['name']}</b>\n\n{step['question']}\n\n"
        "Оцени от 1 до 10:",
        parse_mode="HTML",
        reply_markup=scale_keyboard(step["key"]),
    )
    await state.set_state(SurveyStates.asking_health)


@router.message(Command("checkin"))
async def cmd_checkin(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    await _start_survey(message, state, bot)


@router.callback_query(F.data == "start_checkin")
async def on_start_checkin(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await state.clear()
    await callback.answer()
    await _start_survey(callback, state, bot)


@router.callback_query(F.data == "skip_checkin")
async def on_skip_checkin(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("👌 Хорошо! Увидимся завтра.")
    await state.clear()
    await callback.answer()


# Handle all survey answers (scale 1-10 and skip)
@router.callback_query(StateFilter(SurveyStates))
async def on_survey_answer(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    steps = data["steps"]
    current_step = data["current_step"]
    entry_id = data["entry_id"]

    if current_step >= len(steps):
        await callback.answer()
        return

    step = steps[current_step]
    cb_data = callback.data

    # Parse answer
    value = None
    if cb_data.startswith("skip:"):
        value = None
    elif ":" in cb_data:
        parts = cb_data.split(":")
        try:
            value = int(parts[1])
        except (ValueError, IndexError):
            await callback.answer("Ошибка, попробуй ещё раз")
            return

    # Save answer
    if step["is_custom"]:
        await save_custom_entry(entry_id, step["category_id"], value)
    else:
        await update_entry_sphere(entry_id, step["key"], value)

    # Move to next step
    next_step = current_step + 1
    await state.update_data(current_step=next_step)

    if next_step < len(steps):
        # Ask next question
        next_q = steps[next_step]
        # Set appropriate state
        if not next_q["is_custom"]:
            from bot.services.survey import STATE_BY_KEY
            next_state = STATE_BY_KEY.get(next_q["key"], SurveyStates.asking_custom)
        else:
            next_state = SurveyStates.asking_custom
        await state.set_state(next_state)

        val_text = f"✅ {step['emoji']} {value}/10" if value else f"⏭ {step['emoji']} Пропущено"
        await callback.message.edit_text(
            f"{val_text}\n\n"
            f"{next_q['emoji']} <b>{next_q['name']}</b>\n\n{next_q['question']}\n\n"
            "Оцени от 1 до 10:",
            parse_mode="HTML",
            reply_markup=scale_keyboard(next_q["key"]),
        )
    else:
        # Survey complete
        await complete_entry(entry_id)
        await state.set_state(SurveyStates.completed)

        val_text = f"✅ {step['emoji']} {value}/10" if value else f"⏭ {step['emoji']} Пропущено"
        await callback.message.edit_text(f"{val_text}\n\n⏳ Генерирую колесо баланса...")

        # Generate and send wheel
        await _send_wheel(callback.message, data, bot)
        await state.clear()

    await callback.answer()


async def _send_wheel(message: Message, data: dict, bot: Bot):
    """Generate the balance wheel image and send it."""
    from bot.visualization.wheel import generate_wheel
    from bot.database.queries import get_entry_by_date, get_custom_entries, get_streak

    entry_date = date.fromisoformat(data["user_date"])
    entry = await get_entry_by_date(data["user_id"], entry_date)
    if not entry:
        await message.answer("Не удалось найти запись.")
        return

    custom_entries = await get_custom_entries(entry["id"])
    streak = await get_streak(data["user_id"])

    loop = asyncio.get_event_loop()
    img_bytes = await loop.run_in_executor(
        None,
        generate_wheel,
        entry,
        custom_entries,
        entry_date,
        streak,
    )

    photo = BufferedInputFile(img_bytes, filename="wheel.png")
    await message.answer_photo(
        photo=photo,
        caption=f"🎯 Твоё колесо баланса за <b>{format_date_ru(entry_date)}</b>",
        parse_mode="HTML",
    )


@router.message(Command("today"))
async def cmd_today(message: Message, bot: Bot):
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    user_date = today_in_tz(user["timezone"])
    entry = await get_entry_by_date(user["id"], user_date)

    if not entry or not entry["completed"]:
        await message.answer(
            "Сегодня ты ещё не заполнял колесо. Используй /checkin чтобы начать."
        )
        return

    custom_entries = await get_custom_entries(entry["id"])
    streak = await get_streak(user["id"])

    from bot.visualization.wheel import generate_wheel
    loop = asyncio.get_event_loop()
    img_bytes = await loop.run_in_executor(
        None, generate_wheel, entry, custom_entries, user_date, streak,
    )
    photo = BufferedInputFile(img_bytes, filename="wheel.png")
    await message.answer_photo(
        photo=photo,
        caption=f"🎯 Твоё колесо баланса за <b>{format_date_ru(user_date)}</b>",
        parse_mode="HTML",
    )


@router.message(Command("history"))
async def cmd_history(message: Message, bot: Bot):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "Укажи дату в формате ГГГГ-ММ-ДД.\nПример: <code>/history 2025-01-15</code>",
            parse_mode="HTML",
        )
        return

    try:
        target_date = date.fromisoformat(args[1].strip())
    except ValueError:
        await message.answer("❌ Неверный формат даты. Используй ГГГГ-ММ-ДД")
        return

    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    entry = await get_entry_by_date(user["id"], target_date)
    if not entry or not entry["completed"]:
        await message.answer(f"Нет записи за {format_date_ru(target_date)}.")
        return

    custom_entries = await get_custom_entries(entry["id"])
    streak = 0  # streak only for today

    from bot.visualization.wheel import generate_wheel
    loop = asyncio.get_event_loop()
    img_bytes = await loop.run_in_executor(
        None, generate_wheel, entry, custom_entries, target_date, streak,
    )
    photo = BufferedInputFile(img_bytes, filename="wheel.png")
    await message.answer_photo(
        photo=photo,
        caption=f"🎯 Колесо баланса за <b>{format_date_ru(target_date)}</b>",
        parse_mode="HTML",
    )
