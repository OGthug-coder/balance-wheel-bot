import pytest
from datetime import date

from bot.database.queries import (
    get_or_create_user,
    update_user_settings,
    get_user,
    get_all_active_users,
    get_or_create_entry,
    update_entry_sphere,
    complete_entry,
    get_entry_by_date,
    get_entries_for_period,
    get_streak,
    add_custom_category,
    get_custom_categories,
    delete_custom_category,
    save_custom_entry,
    get_custom_entries,
)


@pytest.mark.asyncio
async def test_create_and_get_user():
    user = await get_or_create_user(123456, "testuser", "Test")
    assert user["telegram_id"] == 123456
    assert user["username"] == "testuser"
    assert user["timezone"] == "Europe/Moscow"
    assert user["reminder_time"] == "21:00"

    # Getting same user returns existing
    user2 = await get_or_create_user(123456)
    assert user2["id"] == user["id"]


@pytest.mark.asyncio
async def test_update_user_settings():
    await get_or_create_user(111, "u1", "U1")
    await update_user_settings(111, timezone="Asia/Tokyo", reminder_time="08:00")

    user = await get_user(111)
    assert user["timezone"] == "Asia/Tokyo"
    assert user["reminder_time"] == "08:00"


@pytest.mark.asyncio
async def test_get_all_active_users():
    await get_or_create_user(1001, "a", "A")
    await get_or_create_user(1002, "b", "B")
    users = await get_all_active_users()
    assert len(users) == 2


@pytest.mark.asyncio
async def test_daily_entry_crud():
    user = await get_or_create_user(200, "u", "U")
    today = date(2025, 6, 15)

    entry = await get_or_create_entry(user["id"], today)
    assert entry["user_id"] == user["id"]
    assert entry["completed"] == 0

    # Idempotent
    entry2 = await get_or_create_entry(user["id"], today)
    assert entry2["id"] == entry["id"]

    # Update spheres
    await update_entry_sphere(entry["id"], "health", 8)
    await update_entry_sphere(entry["id"], "career", 6)
    await complete_entry(entry["id"])

    result = await get_entry_by_date(user["id"], today)
    assert result["health"] == 8
    assert result["career"] == 6
    assert result["completed"] == 1
    assert result["finance"] is None


@pytest.mark.asyncio
async def test_entries_for_period():
    user = await get_or_create_user(300, "u", "U")

    for day in range(1, 6):
        d = date(2025, 3, day)
        entry = await get_or_create_entry(user["id"], d)
        await update_entry_sphere(entry["id"], "health", day)
        await complete_entry(entry["id"])

    entries = await get_entries_for_period(
        user["id"], date(2025, 3, 2), date(2025, 3, 4)
    )
    assert len(entries) == 3
    assert entries[0]["health"] == 2
    assert entries[2]["health"] == 4


@pytest.mark.asyncio
async def test_streak():
    user = await get_or_create_user(400, "u", "U")
    today = date.today()

    # No entries — streak 0
    assert await get_streak(user["id"]) == 0

    # Add today
    e = await get_or_create_entry(user["id"], today)
    await complete_entry(e["id"])
    assert await get_streak(user["id"]) == 1

    # Add yesterday
    yesterday = date.fromordinal(today.toordinal() - 1)
    e2 = await get_or_create_entry(user["id"], yesterday)
    await complete_entry(e2["id"])
    assert await get_streak(user["id"]) == 2


@pytest.mark.asyncio
async def test_custom_categories():
    user = await get_or_create_user(500, "u", "U")

    cat = await add_custom_category(user["id"], "Творчество", "🎨", "Был ли ты креативен?")
    assert cat["name"] == "Творчество"
    assert cat["emoji"] == "🎨"

    cats = await get_custom_categories(user["id"])
    assert len(cats) == 1

    # Add up to 4
    await add_custom_category(user["id"], "Спорт2", "⚽", "Вопрос?")
    await add_custom_category(user["id"], "Музыка", "🎵", "Вопрос?")
    await add_custom_category(user["id"], "Чтение", "📖", "Вопрос?")

    # 5th should fail
    with pytest.raises(ValueError, match="Максимум 4"):
        await add_custom_category(user["id"], "Лишняя", "❌", "Вопрос?")

    # Delete one
    await delete_custom_category(cat["id"])
    cats = await get_custom_categories(user["id"])
    assert len(cats) == 3


@pytest.mark.asyncio
async def test_custom_entries():
    user = await get_or_create_user(600, "u", "U")
    cat = await add_custom_category(user["id"], "Test", "🧪", "Q?")
    entry = await get_or_create_entry(user["id"], date(2025, 1, 1))

    await save_custom_entry(entry["id"], cat["id"], 7)
    results = await get_custom_entries(entry["id"])
    assert len(results) == 1
    assert results[0]["value"] == 7

    # Upsert
    await save_custom_entry(entry["id"], cat["id"], 9)
    results = await get_custom_entries(entry["id"])
    assert results[0]["value"] == 9
