from datetime import datetime, date
import pytz


def now_in_tz(timezone: str) -> datetime:
    return datetime.now(pytz.timezone(timezone))


def today_in_tz(timezone: str) -> date:
    return now_in_tz(timezone).date()


def format_date_ru(d: date) -> str:
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    months = [
        "", "января", "февраля", "марта", "апреля", "мая", "июня",
        "июля", "августа", "сентября", "октября", "ноября", "декабря",
    ]
    return f"{d.day} {months[d.month]} {d.year}, {days[d.weekday()]}"


def validate_time(time_str: str) -> bool:
    try:
        parts = time_str.strip().split(":")
        if len(parts) != 2:
            return False
        h, m = int(parts[0]), int(parts[1])
        return 0 <= h <= 23 and 0 <= m <= 59
    except (ValueError, IndexError):
        return False
