import pytest
from datetime import date


def test_generate_wheel():
    from bot.visualization.wheel import generate_wheel

    entry = {
        "health": 8, "career": 6, "finance": 7, "relationships": 9,
        "friends": 5, "growth": 7, "fun": 8, "mindfulness": 6,
    }
    custom_entries = []
    img = generate_wheel(entry, custom_entries, date(2025, 6, 15), streak=3)
    assert isinstance(img, bytes)
    assert len(img) > 1000  # sanity check: it's a real PNG
    assert img[:4] == b"\x89PNG"


def test_generate_wheel_with_nulls():
    from bot.visualization.wheel import generate_wheel

    entry = {
        "health": 8, "career": None, "finance": 7, "relationships": None,
        "friends": 5, "growth": None, "fun": 8, "mindfulness": 6,
    }
    img = generate_wheel(entry, [], date(2025, 1, 1), streak=0)
    assert img[:4] == b"\x89PNG"


def test_generate_wheel_with_custom():
    from bot.visualization.wheel import generate_wheel

    entry = {
        "health": 5, "career": 5, "finance": 5, "relationships": 5,
        "friends": 5, "growth": 5, "fun": 5, "mindfulness": 5,
    }
    custom = [
        {"emoji": "🎨", "name": "Art", "value": 8},
        {"emoji": "🎵", "name": "Music", "value": 3},
    ]
    img = generate_wheel(entry, custom, date(2025, 6, 1), streak=10)
    assert img[:4] == b"\x89PNG"


def test_generate_line_chart():
    from bot.visualization.charts import generate_line_chart

    entries = [
        {"date": "2025-06-01", "health": 5},
        {"date": "2025-06-02", "health": 7},
        {"date": "2025-06-03", "health": 6},
    ]
    img = generate_line_chart(entries, "health", 7)
    assert img[:4] == b"\x89PNG"


def test_generate_multi_chart():
    from bot.visualization.charts import generate_multi_chart

    entries = [
        {"date": "2025-06-01", "health": 5, "career": 6, "finance": 7,
         "relationships": 8, "friends": 5, "growth": 7, "fun": 8, "mindfulness": 6},
        {"date": "2025-06-02", "health": 7, "career": 8, "finance": 6,
         "relationships": 7, "friends": 6, "growth": 8, "fun": 7, "mindfulness": 5},
    ]
    img = generate_multi_chart(entries, 7)
    assert img[:4] == b"\x89PNG"


def test_generate_week_comparison():
    from bot.visualization.charts import generate_week_comparison

    current = [
        {"health": 8, "career": 7, "finance": 6, "relationships": 9,
         "friends": 5, "growth": 7, "fun": 8, "mindfulness": 6},
    ]
    previous = [
        {"health": 6, "career": 5, "finance": 7, "relationships": 7,
         "friends": 4, "growth": 6, "fun": 6, "mindfulness": 5},
    ]
    img = generate_week_comparison(current, previous)
    assert img[:4] == b"\x89PNG"
