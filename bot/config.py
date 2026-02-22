import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Sphere:
    key: str
    emoji: str
    name: str
    question: str


DEFAULT_SPHERES: list[Sphere] = [
    Sphere("health", "💪", "Здоровье и спорт", "Как ты оцениваешь своё здоровье и самочувствие сегодня?"),
    Sphere("career", "💼", "Карьера и работа", "Насколько ты доволен рабочим днём?"),
    Sphere("finance", "💰", "Финансы", "Как обстоят дела с деньгами сегодня?"),
    Sphere("relationships", "❤️", "Отношения и семья", "Как дела в личных отношениях и семье?"),
    Sphere("friends", "👥", "Друзья и окружение", "Насколько ты доволен общением сегодня?"),
    Sphere("growth", "📚", "Личностный рост", "Узнал что-то новое или развивался сегодня?"),
    Sphere("fun", "🎉", "Отдых и яркость жизни", "Были ли сегодня радость, хобби, развлечения?"),
    Sphere("mindfulness", "🧘", "Духовность и осознанность", "Насколько ты был в гармонии с собой?"),
]

SPHERE_KEYS = [s.key for s in DEFAULT_SPHERES]

# Colors for each default sphere (for visualization)
SPHERE_COLORS: dict[str, str] = {
    "health": "#FF6B6B",
    "career": "#4ECDC4",
    "finance": "#FFD93D",
    "relationships": "#FF8FA3",
    "friends": "#6C5CE7",
    "growth": "#00B894",
    "fun": "#FDCB6E",
    "mindfulness": "#74B9FF",
}

CUSTOM_COLORS = ["#E17055", "#A29BFE", "#55EFC4", "#FAB1A0"]

TIMEZONE_CHOICES = {
    "Москва": "Europe/Moscow",
    "Киев": "Europe/Kyiv",
    "Минск": "Europe/Minsk",
    "Алматы": "Asia/Almaty",
}

TIME_CHOICES = ["19:00", "20:00", "21:00", "22:00", "23:00"]


@dataclass(frozen=True)
class Config:
    bot_token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", ""))
    database_path: str = field(default_factory=lambda: os.getenv("DATABASE_PATH", "data/tracker.db"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    default_timezone: str = field(default_factory=lambda: os.getenv("DEFAULT_TIMEZONE", "Europe/Moscow"))
    default_reminder_time: str = field(default_factory=lambda: os.getenv("DEFAULT_REMINDER_TIME", "21:00"))


config = Config()
