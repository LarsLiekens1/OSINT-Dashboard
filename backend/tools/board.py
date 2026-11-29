# Investigation board: a detective-style corkboard saved in SQLite.
# A "case" holds "nodes" (cards: person, account, email, photo, note, link, ...) placed on a board,
# and "edges" (the strings between pins) that connect two nodes with an optional label.
# Everything is stored locally in the same SQLite database as the search history.
import sqlite3
from contextlib import closing
from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from history import connect

router = APIRouter()

# Card types the frontend knows how to draw (icon + colour). "other" is the catch-all.
NODE_TYPES = {"person", "username", "email", "phone", "domain", "ip", "account", "photo", "link", "note", "location", "other"}
MAX_NODES = 300  # keep one case sane


def init() -> None:
    with closing(connect()) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS board_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS board_nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER NOT NULL REFERENCES board_cases(id) ON DELETE CASCADE,
                type TEXT NOT NULL,
                label TEXT NOT NULL,
                notes TEXT DEFAULT '',
                url TEXT DEFAULT '',
                x REAL NOT NULL DEFAULT 200,
                y REAL NOT NULL DEFAULT 200,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS board_edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id INTEGER NOT NULL REFERENCES board_cases(id) ON DELETE CASCADE,
                source_id INTEGER NOT NULL REFERENCES board_nodes(id) ON DELETE CASCADE,
                target_id INTEGER NOT NULL REFERENCES board_nodes(id) ON DELETE CASCADE,
                label TEXT DEFAULT ''
            );
            """
        )


def db() -> sqlite3.Connection:
    conn = connect()
    conn.execute("PRAGMA foreign_keys = ON")  # make ON DELETE CASCADE actually work
    return conn


def touch(conn: sqlite3.Connection, case_id: int) -> None:
    conn.execute("UPDATE board_cases SET updated_at = ? WHERE id = ?", (now(), case_id))


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def get_case_row(conn: sqlite3.Connection, case_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM board_cases WHERE id = ?", (case_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Case not found.")
    return row


# ---------- models ----------

class CaseIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class NodeIn(BaseModel):
    type: str = Field("note", max_length=20)
    label: str = Field(..., min_length=1, max_length=200)
    notes: str = Field("", max_length=4000)
    url: str = Field("", max_length=2000)
    x: float = 200
    y: float = 200


class NodePatch(BaseModel):
    label: str | None = Field(None, min_length=1, max_length=200)
    notes: str | None = Field(None, max_length=4000)
    url: str | None = Field(None, max_length=2000)
    type: str | None = Field(None, max_length=20)
    x: float | None = None
    y: float | None = None


class EdgeIn(BaseModel):
    source: int
    target: int
    label: str = Field("", max_length=120)


# ---------- cases ----------

@router.get("/board/cases")
def list_cases():
    with closing(db()) as conn:
        rows = conn.execute(
            """SELECT c.*, (SELECT COUNT(*) FROM board_nodes n WHERE n.case_id = c.id) AS nodes
               FROM board_cases c ORDER BY c.updated_at DESC"""
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/board/cases")
def create_case(body: CaseIn):
    with closing(db()) as conn, conn:
        cur = conn.execute("INSERT INTO board_cases (name, created_at, updated_at) VALUES (?, ?, ?)",
                           (body.name.strip(), now(), now()))
    return {"id": cur.lastrowid, "name": body.name.strip()}


@router.patch("/board/cases/{case_id}")
def rename_case(case_id: int, body: CaseIn):
    with closing(db()) as conn, conn:
        get_case_row(conn, case_id)
        conn.execute("UPDATE board_cases SET name = ?, updated_at = ? WHERE id = ?", (body.name.strip(), now(), case_id))
    return {"id": case_id, "name": body.name.strip()}


@router.delete("/board/cases/{case_id}")
def delete_case(case_id: int):
    with closing(db()) as conn, conn:
        get_case_row(conn, case_id)
        conn.execute("DELETE FROM board_cases WHERE id = ?", (case_id,))
    return {"deleted": case_id}


@router.get("/board/cases/{case_id}")
def get_case(case_id: int):
    with closing(db()) as conn:
        case = dict(get_case_row(conn, case_id))
        nodes = [dict(r) for r in conn.execute("SELECT * FROM board_nodes WHERE case_id = ? ORDER BY id", (case_id,))]
        edges = [dict(r) for r in conn.execute("SELECT * FROM board_edges WHERE case_id = ? ORDER BY id", (case_id,))]
    return {"case": case, "nodes": nodes, "edges": edges}


# ---------- nodes ----------

@router.post("/board/cases/{case_id}/nodes")
def add_node(case_id: int, body: NodeIn):
    if body.type not in NODE_TYPES:
        raise HTTPException(400, f"Unknown node type. Allowed: {', '.join(sorted(NODE_TYPES))}.")
    with closing(db()) as conn, conn:
        get_case_row(conn, case_id)
        count = conn.execute("SELECT COUNT(*) FROM board_nodes WHERE case_id = ?", (case_id,)).fetchone()[0]
        if count >= MAX_NODES:
            raise HTTPException(400, f"This case already has the maximum of {MAX_NODES} cards.")
        cur = conn.execute(
            """INSERT INTO board_nodes (case_id, type, label, notes, url, x, y, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (case_id, body.type, body.label.strip(), body.notes, body.url.strip(), body.x, body.y, now()),
        )
        touch(conn, case_id)
    return {"id": cur.lastrowid}


@router.patch("/board/nodes/{node_id}")
def update_node(node_id: int, body: NodePatch):
    fields = body.model_dump(exclude_none=True)
    if "type" in fields and fields["type"] not in NODE_TYPES:
        raise HTTPException(400, "Unknown node type.")
    if not fields:
        return {"id": node_id}
    for key in ("label", "url"):
        if key in fields:
            fields[key] = fields[key].strip()
    with closing(db()) as conn, conn:
        row = conn.execute("SELECT case_id FROM board_nodes WHERE id = ?", (node_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Card not found.")
        sets = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(f"UPDATE board_nodes SET {sets} WHERE id = ?", (*fields.values(), node_id))
        touch(conn, row["case_id"])
    return {"id": node_id}


@router.delete("/board/nodes/{node_id}")
def delete_node(node_id: int):
    with closing(db()) as conn, conn:
        row = conn.execute("SELECT case_id FROM board_nodes WHERE id = ?", (node_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Card not found.")
        conn.execute("DELETE FROM board_nodes WHERE id = ?", (node_id,))
        touch(conn, row["case_id"])
    return {"deleted": node_id}


# ---------- edges ----------

@router.post("/board/cases/{case_id}/edges")
def add_edge(case_id: int, body: EdgeIn):
    if body.source == body.target:
        raise HTTPException(400, "A card cannot be linked to itself.")
    with closing(db()) as conn, conn:
        get_case_row(conn, case_id)
        ids = {r["id"] for r in conn.execute("SELECT id FROM board_nodes WHERE case_id = ?", (case_id,))}
        if body.source not in ids or body.target not in ids:
            raise HTTPException(400, "Both cards must be in this case.")
        exists = conn.execute(
            """SELECT id FROM board_edges WHERE case_id = ?
               AND ((source_id = ? AND target_id = ?) OR (source_id = ? AND target_id = ?))""",
            (case_id, body.source, body.target, body.target, body.source),
        ).fetchone()
        if exists:
            raise HTTPException(409, "These cards are already connected.")
        cur = conn.execute("INSERT INTO board_edges (case_id, source_id, target_id, label) VALUES (?, ?, ?, ?)",
                           (case_id, body.source, body.target, body.label.strip()))
        touch(conn, case_id)
    return {"id": cur.lastrowid}


@router.patch("/board/edges/{edge_id}")
def update_edge(edge_id: int, body: EdgeIn | None = None, label: str = ""):
    with closing(db()) as conn, conn:
        row = conn.execute("SELECT case_id FROM board_edges WHERE id = ?", (edge_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Connection not found.")
        conn.execute("UPDATE board_edges SET label = ? WHERE id = ?", (label[:120].strip(), edge_id))
        touch(conn, row["case_id"])
    return {"id": edge_id}


@router.delete("/board/edges/{edge_id}")
def delete_edge(edge_id: int):
    with closing(db()) as conn, conn:
        row = conn.execute("SELECT case_id FROM board_edges WHERE id = ?", (edge_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Connection not found.")
        conn.execute("DELETE FROM board_edges WHERE id = ?", (edge_id,))
        touch(conn, row["case_id"])
    return {"deleted": edge_id}


init()  # create the tables on startup
