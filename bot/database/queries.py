from datetime import date, datetime
from bot.database.connection import get_db


# ── Users ──

async def get_or_create_user(telegram_id: int, username: str | None = None,
                              first_name: str | None = None) -> dict:
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
    )
    row = await cursor.fetchone()
    if row:
        return dict(row)
    await db.execute(
        "INSERT INTO users (telegram_id, username, first_name) VALUES (?, ?, ?)",
        (telegram_id, username, first_name),
    )
    await db.commit()
    cursor = await db.execute(
        "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
    )
    return dict(await cursor.fetchone())


async def update_user_settings(telegram_id: int, timezone: str | None = None,
                                reminder_time: str | None = None) -> None:
    db = await get_db()
    parts, params = [], []
    if timezone is not None:
        parts.append("timezone = ?")
        params.append(timezone)
    if reminder_time is not None:
        parts.append("reminder_time = ?")
        params.append(reminder_time)
    if not parts:
        return
    params.append(telegram_id)
    await db.execute(
        f"UPDATE users SET {', '.join(parts)} WHERE telegram_id = ?", params
    )
    await db.commit()


async def get_all_active_users() -> list[dict]:
    db = await get_db()
    cursor = await db.execute("SELECT * FROM users WHERE is_active = 1")
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_user(telegram_id: int) -> dict | None:
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
    )
    row = await cursor.fetchone()
    return dict(row) if row else None


# ── Daily entries ──

async def get_or_create_entry(user_id: int, entry_date: date) -> dict:
    db = await get_db()
    date_str = entry_date.isoformat()
    cursor = await db.execute(
        "SELECT * FROM daily_entries WHERE user_id = ? AND date = ?",
        (user_id, date_str),
    )
    row = await cursor.fetchone()
    if row:
        return dict(row)
    await db.execute(
        "INSERT INTO daily_entries (user_id, date) VALUES (?, ?)",
        (user_id, date_str),
    )
    await db.commit()
    cursor = await db.execute(
        "SELECT * FROM daily_entries WHERE user_id = ? AND date = ?",
        (user_id, date_str),
    )
    return dict(await cursor.fetchone())


async def update_entry_sphere(entry_id: int, sphere_key: str, value: int | None) -> None:
    db = await get_db()
    await db.execute(
        f"UPDATE daily_entries SET {sphere_key} = ? WHERE id = ?",
        (value, entry_id),
    )
    await db.commit()


async def complete_entry(entry_id: int) -> None:
    db = await get_db()
    await db.execute(
        "UPDATE daily_entries SET completed = 1 WHERE id = ?", (entry_id,)
    )
    await db.commit()


async def get_entry_by_date(user_id: int, entry_date: date) -> dict | None:
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM daily_entries WHERE user_id = ? AND date = ?",
        (user_id, entry_date.isoformat()),
    )
    row = await cursor.fetchone()
    return dict(row) if row else None


async def get_entries_for_period(user_id: int, start_date: date, end_date: date) -> list[dict]:
    db = await get_db()
    cursor = await db.execute(
        """SELECT * FROM daily_entries
           WHERE user_id = ? AND date >= ? AND date <= ? AND completed = 1
           ORDER BY date""",
        (user_id, start_date.isoformat(), end_date.isoformat()),
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_streak(user_id: int) -> int:
    db = await get_db()
    cursor = await db.execute(
        """SELECT date FROM daily_entries
           WHERE user_id = ? AND completed = 1
           ORDER BY date DESC""",
        (user_id,),
    )
    rows = await cursor.fetchall()
    if not rows:
        return 0
    streak = 0
    expected = date.today()
    for row in rows:
        entry_date = date.fromisoformat(row["date"])
        if entry_date == expected:
            streak += 1
            expected = date.fromordinal(expected.toordinal() - 1)
        elif entry_date < expected:
            break
    return streak


# ── Custom categories ──

async def add_custom_category(user_id: int, name: str, emoji: str, question: str) -> dict:
    db = await get_db()
    cursor = await db.execute(
        "SELECT COUNT(*) as cnt FROM custom_categories WHERE user_id = ? AND is_active = 1",
        (user_id,),
    )
    row = await cursor.fetchone()
    if row["cnt"] >= 4:
        raise ValueError("Максимум 4 кастомные сферы")
    await db.execute(
        """INSERT INTO custom_categories (user_id, name, emoji, question, sort_order)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, name, emoji, question, row["cnt"]),
    )
    await db.commit()
    cursor = await db.execute("SELECT * FROM custom_categories WHERE id = last_insert_rowid()")
    return dict(await cursor.fetchone())


async def get_custom_categories(user_id: int) -> list[dict]:
    db = await get_db()
    cursor = await db.execute(
        """SELECT * FROM custom_categories
           WHERE user_id = ? AND is_active = 1
           ORDER BY sort_order""",
        (user_id,),
    )
    return [dict(r) for r in await cursor.fetchall()]


async def delete_custom_category(category_id: int) -> None:
    db = await get_db()
    await db.execute(
        "UPDATE custom_categories SET is_active = 0 WHERE id = ?", (category_id,)
    )
    await db.commit()


# ── Custom entries ──

async def save_custom_entry(entry_id: int, category_id: int, value: int | None) -> None:
    db = await get_db()
    await db.execute(
        """INSERT INTO custom_entries (entry_id, category_id, value)
           VALUES (?, ?, ?)
           ON CONFLICT(entry_id, category_id) DO UPDATE SET value = ?""",
        (entry_id, category_id, value, value),
    )
    await db.commit()


async def get_custom_entries(entry_id: int) -> list[dict]:
    db = await get_db()
    cursor = await db.execute(
        """SELECT ce.*, cc.name, cc.emoji
           FROM custom_entries ce
           JOIN custom_categories cc ON ce.category_id = cc.id
           WHERE ce.entry_id = ?""",
        (entry_id,),
    )
    return [dict(r) for r in await cursor.fetchall()]


async def get_custom_entries_for_period(user_id: int, category_id: int,
                                         start_date: date, end_date: date) -> list[dict]:
    db = await get_db()
    cursor = await db.execute(
        """SELECT ce.value, de.date
           FROM custom_entries ce
           JOIN daily_entries de ON ce.entry_id = de.id
           WHERE de.user_id = ? AND ce.category_id = ? AND de.date >= ? AND de.date <= ?
           ORDER BY de.date""",
        (user_id, category_id, start_date.isoformat(), end_date.isoformat()),
    )
    return [dict(r) for r in await cursor.fetchall()]
