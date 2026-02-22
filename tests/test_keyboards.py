from bot.keyboards.inline import (
    scale_keyboard,
    timezone_keyboard,
    time_keyboard,
    start_checkin_keyboard,
    stats_period_keyboard,
    categories_manage_keyboard,
)


def test_scale_keyboard():
    kb = scale_keyboard("health")
    rows = kb.inline_keyboard
    assert len(rows) == 3  # two rows of 5 + skip
    assert len(rows[0]) == 5
    assert len(rows[1]) == 5
    assert rows[0][0].callback_data == "health:1"
    assert rows[1][4].callback_data == "health:10"
    assert "skip" in rows[2][0].callback_data.lower() or "skip" in rows[2][0].callback_data


def test_timezone_keyboard():
    kb = timezone_keyboard()
    # 4 cities + "Other"
    assert len(kb.inline_keyboard) == 5


def test_time_keyboard():
    kb = time_keyboard()
    # 5 times + "Other"
    assert len(kb.inline_keyboard) == 6


def test_start_checkin_keyboard():
    kb = start_checkin_keyboard()
    assert len(kb.inline_keyboard) == 2


def test_stats_period_keyboard():
    kb = stats_period_keyboard()
    assert len(kb.inline_keyboard[0]) == 3  # 7, 30, 90


def test_categories_manage_keyboard_empty():
    kb = categories_manage_keyboard([])
    # Only "Add" button
    assert len(kb.inline_keyboard) == 1


def test_categories_manage_keyboard_with_cats():
    cats = [
        {"id": 1, "emoji": "🎨", "name": "Art"},
        {"id": 2, "emoji": "🎵", "name": "Music"},
    ]
    kb = categories_manage_keyboard(cats)
    assert len(kb.inline_keyboard) == 3  # 2 categories + add button
