from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import db_session, init_db
from app.telegram_auth import validate_telegram_web_app_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Events Mini App API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_user_from_init_data(x_telegram_init_data: str | None) -> dict:
    if not x_telegram_init_data and not settings.skip_telegram_auth:
        raise HTTPException(status_code=401, detail="Missing Telegram init data")
    user = validate_telegram_web_app_data(x_telegram_init_data or "")
    if not user or not user.get("id"):
        raise HTTPException(status_code=401, detail="Invalid Telegram auth")
    return user


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/api/events")
async def list_events(
    x_telegram_init_data: str | None = Header(None, alias="X-Telegram-Init-Data"),
):
    user = get_user_from_init_data(x_telegram_init_data)
    uid = int(user["id"])
    async with db_session() as db:
        cur = await db.execute(
            """
            SELECT e.id, e.title, e.description, e.starts_at, e.location, e.max_participants,
                   (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS registered_count,
                   EXISTS(SELECT 1 FROM registrations r WHERE r.event_id = e.id AND r.user_id = ?) AS me_registered
            FROM events e
            ORDER BY e.starts_at ASC
            """,
            (uid,),
        )
        rows = await cur.fetchall()
    return {
        "events": [
            {
                "id": r["id"],
                "title": r["title"],
                "description": r["description"],
                "starts_at": r["starts_at"],
                "location": r["location"],
                "max_participants": r["max_participants"],
                "registered_count": r["registered_count"],
                "me_registered": bool(r["me_registered"]),
            }
            for r in rows
        ]
    }


@app.post("/api/events/{event_id}/register")
async def register(
    event_id: int,
    x_telegram_init_data: str | None = Header(None, alias="X-Telegram-Init-Data"),
):
    user = get_user_from_init_data(x_telegram_init_data)
    uid = int(user["id"])
    username = user.get("username")
    first_name = user.get("first_name") or ""

    async with db_session() as db:
        cur = await db.execute(
            "SELECT id, max_participants FROM events WHERE id = ?",
            (event_id,),
        )
        ev = await cur.fetchone()
        if not ev:
            raise HTTPException(status_code=404, detail="Event not found")

        cur = await db.execute(
            "SELECT COUNT(*) FROM registrations WHERE event_id = ?",
            (event_id,),
        )
        cnt_row = await cur.fetchone()
        count = cnt_row[0] if cnt_row else 0
        max_p = ev["max_participants"]
        if max_p is not None and count >= max_p:
            raise HTTPException(status_code=400, detail="Event is full")

        try:
            await db.execute(
                """
                INSERT INTO registrations (event_id, user_id, username, first_name)
                VALUES (?, ?, ?, ?)
                """,
                (event_id, uid, username, first_name),
            )
            await db.commit()
        except aiosqlite.IntegrityError:
            await db.rollback()
            raise HTTPException(status_code=400, detail="Already registered")

    return {"ok": True, "registered": True}


@app.delete("/api/events/{event_id}/register")
async def unregister(
    event_id: int,
    x_telegram_init_data: str | None = Header(None, alias="X-Telegram-Init-Data"),
):
    user = get_user_from_init_data(x_telegram_init_data)
    uid = int(user["id"])

    async with db_session() as db:
        cur = await db.execute(
            "DELETE FROM registrations WHERE event_id = ? AND user_id = ?",
            (event_id, uid),
        )
        await db.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Not registered")

    return {"ok": True, "registered": False}


# Статика Vue: соберите фронт в web/dist
_web_dist = Path(__file__).resolve().parent.parent / "web" / "dist"
if _web_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_web_dist), html=True), name="static")
