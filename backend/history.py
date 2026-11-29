# Zoekgeschiedenis in SQLite (ingebouwd in Python, geen aparte databaseserver nodig).
import sqlite3
from contextlib import closing
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query

import config

router = APIRouter()


def connect() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row  # rijen als dict-achtige objecten
    return conn


def init() -> None:
    with closing(connect()) as conn, conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS history (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   tool TEXT NOT NULL,
                   query TEXT NOT NULL,
                   summary TEXT,
                   created_at TEXT NOT NULL
               )"""
        )


def add(tool: str, query: str, summary: str = "") -> None:
    # Parameters (?) i.p.v. f-strings: zo is SQL-injectie onmogelijk
    with closing(connect()) as conn, conn:
        conn.execute(
            "INSERT INTO history (tool, query, summary, created_at) VALUES (?, ?, ?, ?)",
            (tool, query[:500], summary[:500], datetime.now().isoformat(timespec="seconds")),
        )


@router.get("/history")
def list_history(tool: str | None = Query(None, max_length=20), limit: int = Query(200, ge=1, le=1000)):
    sql, args = "SELECT * FROM history", []
    if tool:
        sql, args = sql + " WHERE tool = ?", [tool]
    with closing(connect()) as conn:
        rows = conn.execute(sql + " ORDER BY id DESC LIMIT ?", [*args, limit]).fetchall()
    return [dict(r) for r in rows]


@router.delete("/history")
def clear_history():
    with closing(connect()) as conn, conn:
        deleted = conn.execute("DELETE FROM history").rowcount
    return {"deleted": deleted}


@router.delete("/history/{item_id}")
def delete_item(item_id: int):
    with closing(connect()) as conn, conn:
        if conn.execute("DELETE FROM history WHERE id = ?", (item_id,)).rowcount == 0:
            raise HTTPException(404, "Item niet gevonden.")
    return {"deleted": 1}


init()  # tabel aanmaken bij het opstarten
