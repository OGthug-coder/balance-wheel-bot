import asyncio
from datetime import timedelta, date

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from bot.config import DEFAULT_SPHERES, SPHERE_KEYS
from bot.database.queries import (
    get_or_create_user, get_entries_for_period, get_custom_categories,
    get_custom_entries, get_entry_by_date, get_streak,
)
from bot.keyboards.inline import stats_period_keyboard, stats_sphere_keyboard
from bot.utils.helpers import today_in_tz, format_date_ru

router = Router()


class StatsStates(StatesGroup):
    choosing_sphere = State()
    choosing_period = State()


@router.message(Command("stats"))
async def cmd_stats(message: Message, state: FSMContext):
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    custom_cats = await get_custom_categories(user["id"])
    await message.answer(
        "📊 <b>Статистика</b>\n\nВыбери сферу для графика:",
        parse_mode="HTML",
        reply_markup=stats_sphere_keyboard(custom_cats),
    )
    await state.set_state(StatsStates.choosing_sphere)


@router.callback_query(StatsStates.choosing_sphere, F.data.startswith("sphere_stats:"))
async def on_sphere_choice(callback: CallbackQuery, state: FSMContext):
    sphere = callback.data.split(":", 1)[1]
    await state.update_data(stats_sphere=sphere)
    await callback.message.edit_text(
        "Выбери период:",
        reply_markup=stats_period_keyboard(),
    )
    await state.set_state(StatsStates.choosing_period)
    await callback.answer()


@router.callback_query(StatsStates.choosing_period, F.data.startswith("stats:"))
async def on_period_choice(callback: CallbackQuery, state: FSMContext, bot: Bot):
    days = int(callback.data.split(":")[1])
    data = await state.get_data()
    sphere = data.get("stats_sphere", "all")

    user = await get_or_create_user(
        callback.from_user.id, callback.from_user.username, callback.from_user.first_name
    )
    user_date = today_in_tz(user["timezone"])
    start = user_date - timedelta(days=days)
    entries = await get_entries_for_period(user["id"], start, user_date)

    if not entries:
        await callback.message.edit_text(
            f"Нет данных за последние {days} дней. Заполняй /checkin каждый день!"
        )
        await state.clear()
        await callback.answer()
        return

    from bot.visualization.charts import generate_line_chart, generate_multi_chart

    loop = asyncio.get_event_loop()
    if sphere == "all":
        img_bytes = await loop.run_in_executor(
            None, generate_multi_chart, entries, days,
        )
        caption = f"📊 Все сферы за {days} дней"
    else:
        img_bytes = await loop.run_in_executor(
            None, generate_line_chart, entries, sphere, days,
        )
        # Find sphere name
        name = sphere
        for s in DEFAULT_SPHERES:
            if s.key == sphere:
                name = f"{s.emoji} {s.name}"
                break
        caption = f"📊 {name} за {days} дней"

    photo = BufferedInputFile(img_bytes, filename="stats.png")
    await callback.message.answer_photo(photo=photo, caption=caption)
    await state.clear()
    await callback.answer()


@router.message(Command("week"))
async def cmd_week(message: Message, bot: Bot):
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    user_date = today_in_tz(user["timezone"])

    # Current week
    week_start = user_date - timedelta(days=6)
    entries = await get_entries_for_period(user["id"], week_start, user_date)

    if not entries:
        await message.answer("Нет данных за эту неделю. Начни с /checkin!")
        return

    # Previous week
    prev_start = week_start - timedelta(days=7)
    prev_end = week_start - timedelta(days=1)
    prev_entries = await get_entries_for_period(user["id"], prev_start, prev_end)

    from bot.visualization.charts import generate_week_comparison
    loop = asyncio.get_event_loop()
    img_bytes = await loop.run_in_executor(
        None, generate_week_comparison, entries, prev_entries,
    )

    photo = BufferedInputFile(img_bytes, filename="week.png")
    await message.answer_photo(
        photo=photo,
        caption="📊 <b>Сравнение: эта неделя vs прошлая</b>",
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "🎯 <b>Колесо Баланса — команды</b>\n\n"
        "/checkin — заполнить колесо баланса\n"
        "/today — показать сегодняшнее колесо\n"
        "/history ГГГГ-ММ-ДД — колесо за дату\n"
        "/stats — графики динамики\n"
        "/week — сравнение этой недели с прошлой\n"
        "/addcategory — добавить свою сферу\n"
        "/mycategories — управление сферами\n"
        "/settings — время и часовой пояс\n"
        "/help — эта справка",
        parse_mode="HTML",
    )
