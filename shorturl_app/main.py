import os
import secrets
import sqlite3
import string
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DB_PATH = os.getenv("DB_PATH", os.path.join("data", "shorturl.db"))
ALPHABET = string.ascii_letters + string.digits
SHORT_ID_LEN = 6


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS urls (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL,
                created_at TEXT NOT NULL,
                clicks INTEGER NOT NULL DEFAULT 0
            )
            """
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()  # таблица создаётся при старте, если её нет
    yield


app = FastAPI(title="Short URL Service", version="1.0.0", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str


class Stats(BaseModel):
    short_id: str
    full_url: str
    created_at: str
    clicks: int


def generate_short_id(conn: sqlite3.Connection) -> str:
    while True:
        short_id = "".join(secrets.choice(ALPHABET) for _ in range(SHORT_ID_LEN))
        exists = conn.execute(
            "SELECT 1 FROM urls WHERE short_id = ?", (short_id,)
        ).fetchone()
        if not exists:
            return short_id


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(body: ShortenRequest, request: Request):
    full_url = str(body.url)
    with get_conn() as conn:
        short_id = generate_short_id(conn)
        conn.execute(
            "INSERT INTO urls (short_id, full_url, created_at) VALUES (?, ?, ?)",
            (short_id, full_url, datetime.now(timezone.utc).isoformat()),
        )
    return ShortenResponse(
        short_id=short_id,
        short_url=f"{str(request.base_url).rstrip('/')}/{short_id}",
        full_url=full_url,
    )


@app.get("/stats/{short_id}", response_model=Stats)
def stats(short_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM urls WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return Stats(**dict(row))


@app.get("/{short_id}")
def redirect(short_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT full_url FROM urls WHERE short_id = ?", (short_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
        conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short_id = ?", (short_id,)
        )
    return RedirectResponse(url=row["full_url"], status_code=307)
