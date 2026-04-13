import aiosqlite
from contextlib import asynccontextmanager
from pathlib import Path

from app.config import settings


SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    starts_at TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    max_participants INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL,
    username TEXT,
    first_name TEXT,
    registered_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(event_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_reg_event ON registrations(event_id);
CREATE INDEX IF NOT EXISTS idx_reg_user ON registrations(user_id);
"""

SEED_EVENTS = [
    (
        "Воркшоп: Vue 3 и мини-приложения",
        "Практический разбор Telegram Web Apps и интеграции с ботом.",
        "2026-05-15T18:00:00",
        "Онлайн",
        40,
    ),
    (
        "Митап Python: FastAPI + aiogram",
        "Архитектура бэкенда для ботов и веб-приложений.",
        "2026-05-22T19:00:00",
        "Москва, коворкинг",
        60,
    ),
    (
        "Открытая лекция: SQLite в продакшене",
        "Паттерны, миграции и производительность.",
        "2026-06-01T17:30:00",
        "Онлайн",
        None,
    ),
]


@asynccontextmanager
async def db_session():
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(str(path)) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA foreign_keys = ON")
        yield db


async def init_db() -> None:
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(settings.database_path) as db:
        await db.executescript(SCHEMA)
        cur = await db.execute("SELECT COUNT(*) AS c FROM events")
        row = await cur.fetchone()
        if row and row[0] == 0:
            for title, desc, starts, loc, max_p in SEED_EVENTS:
                await db.execute(
                    """
                    INSERT INTO events (title, description, starts_at, location, max_participants)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (title, desc, starts, loc, max_p),
                )
            await db.commit()
