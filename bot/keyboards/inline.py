from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.config import TIMEZONE_CHOICES, TIME_CHOICES


def scale_keyboard(sphere_key: str) -> InlineKeyboardMarkup:
    row1 = [
        InlineKeyboardButton(text=str(i), callback_data=f"{sphere_key}:{i}")
        for i in range(1, 6)
    ]
    row2 = [
        InlineKeyboardButton(text=str(i), callback_data=f"{sphere_key}:{i}")
        for i in range(6, 11)
    ]
    skip = [InlineKeyboardButton(text="⏭ Пропустить", callback_data=f"skip:{sphere_key}")]
    return InlineKeyboardMarkup(inline_keyboard=[row1, row2, skip])


def timezone_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=name, callback_data=f"tz:{tz}")]
        for name, tz in TIMEZONE_CHOICES.items()
    ]
    buttons.append([InlineKeyboardButton(text="🌍 Другой...", callback_data="tz:other")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def time_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"🕐 {t}", callback_data=f"time:{t}")]
        for t in TIME_CHOICES
    ]
    buttons.append([InlineKeyboardButton(text="⌨️ Другое", callback_data="time:other")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def start_checkin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Да, поехали!", callback_data="start_checkin")],
        [InlineKeyboardButton(text="⏰ Нет, завтра", callback_data="skip_checkin")],
    ])


def reminder_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Начать", callback_data="start_checkin")],
        [InlineKeyboardButton(text="⏭ Пропустить", callback_data="skip_checkin")],
    ])


def stats_period_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="7 дней", callback_data="stats:7"),
            InlineKeyboardButton(text="30 дней", callback_data="stats:30"),
            InlineKeyboardButton(text="90 дней", callback_data="stats:90"),
        ],
    ])


def stats_sphere_keyboard(custom_categories: list[dict] | None = None) -> InlineKeyboardMarkup:
    from bot.config import DEFAULT_SPHERES
    buttons = []
    for s in DEFAULT_SPHERES:
        buttons.append([InlineKeyboardButton(
            text=f"{s.emoji} {s.name}", callback_data=f"sphere_stats:{s.key}"
        )])
    if custom_categories:
        for cat in custom_categories:
            buttons.append([InlineKeyboardButton(
                text=f"{cat['emoji']} {cat['name']}",
                callback_data=f"sphere_stats:custom_{cat['id']}"
            )])
    buttons.append([InlineKeyboardButton(text="📊 Все сферы", callback_data="sphere_stats:all")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def categories_manage_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for cat in categories:
        buttons.append([
            InlineKeyboardButton(
                text=f"{cat['emoji']} {cat['name']}",
                callback_data=f"cat_info:{cat['id']}"
            ),
            InlineKeyboardButton(
                text="❌", callback_data=f"cat_del:{cat['id']}"
            ),
        ])
    if len(categories) < 4:
        buttons.append([InlineKeyboardButton(
            text="➕ Добавить сферу", callback_data="cat_add"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_delete_keyboard(category_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"cat_confirm_del:{category_id}"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cat_cancel_del"),
        ]
    ])
