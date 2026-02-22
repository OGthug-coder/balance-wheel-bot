# CLAUDE.md — Колесо Баланса / Life Balance Wheel Telegram Bot

## Описание проекта

Telegram-бот, который каждый день в выбранное пользователем время задаёт 8 вопросов по классическим сферам колеса баланса жизни (шкала 1–10). После ответов — рисует колесо баланса (polar/radar chart) в виде красивой PNG-карточки и отправляет пользователю. Все данные сохраняются, можно смотреть динамику по дням.

## Сферы колеса баланса (8 штук, фиксированные)

| # | Ключ | Эмодзи | Сфера | Вопрос для бота |
|---|------|--------|-------|-----------------|
| 1 | health | 💪 | Здоровье и спорт | Как ты оцениваешь своё здоровье и самочувствие сегодня? |
| 2 | career | 💼 | Карьера и работа | Насколько ты доволен рабочим днём? |
| 3 | finance | 💰 | Финансы | Как обстоят дела с деньгами сегодня? |
| 4 | relationships | ❤️ | Отношения и семья | Как дела в личных отношениях и семье? |
| 5 | friends | 👥 | Друзья и окружение | Насколько ты доволен общением сегодня? |
| 6 | growth | 📚 | Личностный рост | Узнал что-то новое или развивался сегодня? |
| 7 | fun | 🎉 | Отдых и яркость жизни | Были ли сегодня радость, хобби, развлечения? |
| 8 | mindfulness | 🧘 | Духовность и осознанность | Насколько ты был в гармонии с собой? |

Каждый вопрос — ответ по шкале 1–10 через inline-кнопки. Кнопка «Пропустить» для каждого вопроса (записывается NULL).

Пользователь может добавить свои кастомные сферы (до 4 штук) через /addcategory. Кастомные сферы — только шкала 1–10, пользователь задаёт название, эмодзи и текст вопроса. Кастомные сферы рисуются на колесе наравне с основными.

## Стек

- Python 3.11+
- aiogram 3.x (async)
- SQLite через aiosqlite
- Pillow — генерация колеса баланса (PNG-карточка)
- matplotlib — графики динамики за период
- APScheduler — ежедневные напоминания
- python-dotenv
- pytz

## Структура проекта

```
life-balance-bot/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Точка входа: init бота, диспетчера, scheduler, БД
│   ├── config.py            # Загрузка .env, константы (список сфер, тексты)
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── start.py         # /start — онбординг: часовой пояс → время → подтверждение
│   │   ├── checkin.py       # /checkin — FSM опроса: 8 вопросов → карточка
│   │   ├── stats.py         # /stats, /week — графики динамики
│   │   ├── settings.py      # /settings — время, часовой пояс
│   │   └── categories.py    # /addcategory, /mycategories — кастомные сферы
│   ├── keyboards/
│   │   ├── __init__.py
│   │   └── inline.py        # Шкала 1-10, да/нет, навигация
│   ├── services/
│   │   ├── __init__.py
│   │   ├── scheduler.py     # APScheduler: cron-job на reminder_time пользователя
│   │   └── survey.py        # FSM: цепочка вопросов, сохранение ответов
│   ├── visualization/
│   │   ├── __init__.py
│   │   ├── wheel.py         # Pillow + matplotlib: рисование колеса баланса (PNG)
│   │   └── charts.py        # matplotlib: линейные графики динамики за период
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py    # aiosqlite: подключение, создание таблиц
│   │   └── queries.py       # CRUD: users, entries, custom_categories
│   └── utils/
│       ├── __init__.py
│       └── helpers.py       # Форматирование, валидация
├── assets/
│   └── fonts/               # TTF шрифты (Inter или Montserrat)
├── data/                    # tracker.db создаётся автоматически
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── CLAUDE.md
```

## Схема базы данных

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id BIGINT UNIQUE NOT NULL,
    username TEXT,
    first_name TEXT,
    timezone TEXT DEFAULT 'Europe/Moscow',
    reminder_time TEXT DEFAULT '21:00',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1
);

CREATE TABLE daily_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    date DATE NOT NULL,
    health INTEGER,          -- 1-10
    career INTEGER,          -- 1-10
    finance INTEGER,         -- 1-10
    relationships INTEGER,   -- 1-10
    friends INTEGER,         -- 1-10
    growth INTEGER,          -- 1-10
    fun INTEGER,             -- 1-10
    mindfulness INTEGER,     -- 1-10
    completed BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    UNIQUE(user_id, date)
);

CREATE TABLE custom_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    emoji TEXT NOT NULL,
    question TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE custom_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    value INTEGER,           -- 1-10
    FOREIGN KEY (entry_id) REFERENCES daily_entries(id),
    FOREIGN KEY (category_id) REFERENCES custom_categories(id),
    UNIQUE(entry_id, category_id)
);
```

## Команды бота

| Команда | Описание |
|---------|----------|
| /start | Онбординг: приветствие → часовой пояс → время напоминания → готово |
| /checkin | Запустить опрос вручную |
| /stats | Графики: выбор сферы и периода (7 / 30 / 90 дней) |
| /week | Быстро: колесо со средними за неделю + сравнение с прошлой |
| /today | Показать сегодняшнее колесо (если заполнено) |
| /history | Колесо за конкретную дату |
| /addcategory | Добавить кастомную сферу (имя, эмодзи, вопрос) |
| /mycategories | Управление кастомными сферами |
| /settings | Изменить время и часовой пояс |
| /help | Справка |

## Визуализация

### Колесо баланса (ежедневная карточка)

PNG ~1080×1080. Генерируется через matplotlib (polar plot) + Pillow (оформление).

Содержимое карточки:
- Заголовок: дата и день недели
- **Колесо баланса** — polar area chart / radar chart с 8+ секторами
  - Каждый сектор закрашен от центра до значения (1–10)
  - Цвет каждого сектора свой (фиксированная палитра)
  - Подписи сфер с эмодзи по краям
  - Числовые значения на каждом секторе
- Средний балл крупно
- Streak: сколько дней подряд
- Тёмный фон, современный стиль

### Графики динамики (/stats)

- Линейный график одной сферы за период
- Мультилинейный: все 8 сфер на одном графике
- Столбчатая: средние за эту неделю vs прошлую
- Тёмный фон (#1a1a2e), цветные линии

## Логика опроса (FSM)

aiogram StatesGroup. Простая линейная цепочка:

```
SurveyStates:
    asking_health
    asking_career
    asking_finance
    asking_relationships
    asking_friends
    asking_growth
    asking_fun
    asking_mindfulness
    asking_custom_1 ... asking_custom_N  (если есть кастомные)
    completed
```

На каждом шаге — inline-кнопки 1–10 (два ряда по 5) + кнопка «Пропустить».
После последнего ответа → сохранить в БД → сгенерировать колесо → отправить PNG.

callback_data формат: `sphere:value`, например `health:7`, `career:3`, `custom_1:8`, `skip:health`.

## Планировщик

- При /start создаётся APScheduler cron-job: отправка первого сообщения опроса в reminder_time
- Сообщение: «Привет! Время подвести итоги дня 🌙 [Начать ✍️] [Пропустить]»
- При изменении времени — пересоздать job
- При перезапуске бота — восстановить все job-ы из таблицы users

## Онбординг (/start)

1. «Привет! Я бот "Колесо Баланса". Каждый день я буду задавать тебе 8 вопросов по ключевым сферам жизни и рисовать твоё колесо баланса.»
2. Выбор часового пояса: [Москва] [Киев] [Минск] [Алматы] [Другой...]
3. Выбор времени: [19:00] [20:00] [21:00] [22:00] [23:00] [Другое]
4. «Готово! Буду писать тебе каждый день в 21:00. Хочешь заполнить первое колесо прямо сейчас? [Да, поехали!] [Нет, завтра]»

## .env

```
BOT_TOKEN=telegram_bot_token
DATABASE_PATH=data/tracker.db
LOG_LEVEL=INFO
DEFAULT_TIMEZONE=Europe/Moscow
DEFAULT_REMINDER_TIME=21:00
```

## requirements.txt

```
aiogram>=3.4.0
aiosqlite>=0.19.0
APScheduler>=3.10.0
Pillow>=10.0.0
matplotlib>=3.8.0
numpy>=1.26.0
python-dotenv>=1.0.0
pytz>=2024.1
```

## Важные детали

- Генерация PNG — в run_in_executor, чтобы не блокировать event loop
- Отправка картинки — BufferedInputFile из aiogram (не сохранять на диск)
- Inline-кнопки шкалы: 2 ряда по 5: [1][2][3][4][5] и [6][7][8][9][10]
- Шрифты: TTF в assets/fonts/, загружать через ImageFont.truetype()
- Все времена хранить в UTC, конвертировать для отображения
- Docker: python:3.11-slim

## Порядок разработки

1. config.py + .env
2. database/ — connection.py (создание таблиц), queries.py (CRUD)
3. main.py — инициализация
4. keyboards/inline.py — шкала 1-10, кнопки навигации
5. services/survey.py — FSM опроса
6. handlers/start.py — онбординг
7. handlers/checkin.py — обработка опроса
8. visualization/wheel.py — генерация колеса баланса (главная фича)
9. services/scheduler.py — ежедневные напоминания
10. handlers/categories.py — кастомные сферы
11. visualization/charts.py — графики динамики
12. handlers/stats.py — команды статистики
13. handlers/settings.py — настройки
14. Dockerfile
