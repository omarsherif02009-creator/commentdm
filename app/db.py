import os
import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    media_id TEXT NOT NULL,            -- reel/post ID, or * for any post
    keywords TEXT NOT NULL DEFAULT '',
    dm_text TEXT NOT NULL DEFAULT '',
    comment_reply TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS processed_comments (
    comment_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comment_id TEXT,
    username TEXT,
    comment_text TEXT,
    media_id TEXT,
    status TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


@contextmanager
def connect():
    path = config.get("DB_PATH", "data/commentdm.db")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db() -> None:
    with connect() as con:
        con.executescript(SCHEMA)


def list_rules():
    with connect() as con:
        return con.execute("SELECT * FROM rules ORDER BY id DESC").fetchall()


def add_rule(media_id: str, keywords: str, dm_text: str, comment_reply: str) -> None:
    with connect() as con:
        con.execute(
            "INSERT INTO rules (media_id, keywords, dm_text, comment_reply) VALUES (?,?,?,?)",
            (media_id.strip() or "*", keywords.strip(), dm_text.strip(), comment_reply.strip()),
        )


def delete_rule(rule_id: int) -> None:
    with connect() as con:
        con.execute("DELETE FROM rules WHERE id = ?", (rule_id,))


def find_rule(media_id: str):
    """Exact post/reel rule first, then the catch-all rule (*)."""
    with connect() as con:
        for mid in (media_id, "*"):
            row = con.execute(
                "SELECT * FROM rules WHERE media_id = ? ORDER BY id DESC LIMIT 1", (mid,)
            ).fetchone()
            if row:
                return row
    return None


def claim_comment(comment_id: str) -> bool:
    """Atomically mark a comment as handled. False means it was already handled."""
    with connect() as con:
        cur = con.execute(
            "INSERT OR IGNORE INTO processed_comments (comment_id) VALUES (?)", (comment_id,)
        )
        return cur.rowcount == 1


def add_log(comment_id, username, comment_text, media_id, status, detail="") -> None:
    with connect() as con:
        con.execute(
            "INSERT INTO logs (comment_id, username, comment_text, media_id, status, detail)"
            " VALUES (?,?,?,?,?,?)",
            (comment_id, username, comment_text, media_id, status, detail),
        )


def recent_logs(limit: int = 50):
    with connect() as con:
        return con.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
