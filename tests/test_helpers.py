from datetime import date
from bot.utils.helpers import format_date_ru, validate_time, today_in_tz


def test_format_date_ru():
    d = date(2025, 6, 15)  # Sunday
    result = format_date_ru(d)
    assert "15" in result
    assert "июня" in result
    assert "Вс" in result


def test_validate_time():
    assert validate_time("21:00") is True
    assert validate_time("00:00") is True
    assert validate_time("23:59") is True
    assert validate_time("24:00") is False
    assert validate_time("abc") is False
    assert validate_time("12") is False
    assert validate_time("12:60") is False
    assert validate_time("") is False


def test_today_in_tz():
    d = today_in_tz("Europe/Moscow")
    assert isinstance(d, date)
