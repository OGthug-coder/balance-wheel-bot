from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from bot.database.queries import (
    get_or_create_user, get_custom_categories,
    add_custom_category, delete_custom_category,
)
from bot.keyboards.inline import categories_manage_keyboard, confirm_delete_keyboard

router = Router()


class AddCategoryStates(StatesGroup):
    waiting_name = State()
    waiting_emoji = State()
    waiting_question = State()


@router.message(Command("mycategories"))
async def cmd_mycategories(message: Message):
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    cats = await get_custom_categories(user["id"])
    if not cats:
        await message.answer(
            "У тебя пока нет кастомных сфер.\n"
            "Используй /addcategory чтобы добавить (до 4 штук)."
        )
        return
    text = "📋 <b>Твои кастомные сферы:</b>\n\n"
    for cat in cats:
        text += f"{cat['emoji']} {cat['name']}\n"
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=categories_manage_keyboard(cats),
    )


@router.message(Command("addcategory"))
async def cmd_addcategory(message: Message, state: FSMContext):
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )
    cats = await get_custom_categories(user["id"])
    if len(cats) >= 4:
        await message.answer("❌ Максимум 4 кастомные сферы. Удали одну через /mycategories.")
        return

    await message.answer("Введи <b>название</b> новой сферы (например: Творчество):", parse_mode="HTML")
    await state.set_state(AddCategoryStates.waiting_name)


@router.callback_query(F.data == "cat_add")
async def on_cat_add(callback: CallbackQuery, state: FSMContext):
    user = await get_or_create_user(
        callback.from_user.id, callback.from_user.username, callback.from_user.first_name
    )
    cats = await get_custom_categories(user["id"])
    if len(cats) >= 4:
        await callback.answer("Максимум 4 кастомные сферы", show_alert=True)
        return
    await callback.message.answer(
        "Введи <b>название</b> новой сферы (например: Творчество):", parse_mode="HTML"
    )
    await state.set_state(AddCategoryStates.waiting_name)
    await callback.answer()


@router.message(AddCategoryStates.waiting_name)
async def on_category_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) > 30:
        await message.answer("❌ Слишком длинное название (макс 30 символов). Попробуй ещё.")
        return
    await state.update_data(cat_name=name)
    await message.answer("Теперь отправь <b>эмодзи</b> для этой сферы (один символ):", parse_mode="HTML")
    await state.set_state(AddCategoryStates.waiting_emoji)


@router.message(AddCategoryStates.waiting_emoji)
async def on_category_emoji(message: Message, state: FSMContext):
    emoji = message.text.strip()
    if len(emoji) > 4:
        await message.answer("❌ Отправь один эмодзи.")
        return
    await state.update_data(cat_emoji=emoji)
    await message.answer(
        "Теперь введи <b>вопрос</b>, который я буду задавать "
        "(например: Насколько ты был креативен сегодня?):",
        parse_mode="HTML",
    )
    await state.set_state(AddCategoryStates.waiting_question)


@router.message(AddCategoryStates.waiting_question)
async def on_category_question(message: Message, state: FSMContext):
    question = message.text.strip()
    if len(question) > 200:
        await message.answer("❌ Вопрос слишком длинный (макс 200 символов).")
        return

    data = await state.get_data()
    user = await get_or_create_user(
        message.from_user.id, message.from_user.username, message.from_user.first_name
    )

    try:
        cat = await add_custom_category(
            user["id"], data["cat_name"], data["cat_emoji"], question
        )
    except ValueError as e:
        await message.answer(f"❌ {e}")
        await state.clear()
        return

    await message.answer(
        f"✅ Сфера добавлена!\n\n"
        f"{cat['emoji']} <b>{cat['name']}</b>\n"
        f"Вопрос: {cat['question']}",
        parse_mode="HTML",
    )
    await state.clear()


@router.callback_query(F.data.startswith("cat_del:"))
async def on_cat_delete(callback: CallbackQuery):
    cat_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "Удалить эту сферу? Данные ответов сохранятся, но сфера больше не будет появляться в опросе.",
        reply_markup=confirm_delete_keyboard(cat_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cat_confirm_del:"))
async def on_cat_confirm_delete(callback: CallbackQuery):
    cat_id = int(callback.data.split(":")[1])
    await delete_custom_category(cat_id)
    await callback.message.edit_text("✅ Сфера удалена.")
    await callback.answer()


@router.callback_query(F.data == "cat_cancel_del")
async def on_cat_cancel_delete(callback: CallbackQuery):
    await callback.message.edit_text("Отменено.")
    await callback.answer()
