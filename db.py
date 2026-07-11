import sqlite3
import json
import os
from typing import Optional


DB_PATH = os.environ.get("DB_PATH", "gifts_bot.db")


class Database:
    def __init__(self, path: str = DB_PATH):
        self.path = path

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    chat_id     INTEGER PRIMARY KEY,
                    tracking    INTEGER NOT NULL DEFAULT 0,
                    filters     TEXT    NOT NULL DEFAULT '{}',
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS seen_gifts (
                    gift_id  TEXT PRIMARY KEY,
                    seen_at  TEXT NOT NULL DEFAULT (datetime('now'))
                );
            """)

    # ---------- users ----------

    def get_user(self, chat_id: int) -> Optional[dict]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE chat_id = ?", (chat_id,)
            ).fetchone()
            if row:
                d = dict(row)
                d["filters"] = json.loads(d["filters"])
                return d
            return None

    def ensure_user(self, chat_id: int) -> dict:
        user = self.get_user(chat_id)
        if user:
            return user
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO users (chat_id) VALUES (?)", (chat_id,)
            )
        return self.get_user(chat_id)

    def set_tracking(self, chat_id: int, enabled: bool):
        self.ensure_user(chat_id)
        with self._conn() as conn:
            conn.execute(
                "UPDATE users SET tracking = ? WHERE chat_id = ?",
                (1 if enabled else 0, chat_id)
            )

    def set_filter(self, chat_id: int, key: str, value: Optional[str]):
        user = self.ensure_user(chat_id)
        filters = user["filters"]
        if value:
            filters[key] = value
        else:
            filters.pop(key, None)
        with self._conn() as conn:
            conn.execute(
                "UPDATE users SET filters = ? WHERE chat_id = ?",
                (json.dumps(filters), chat_id)
            )

    def get_tracking_users(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM users WHERE tracking = 1"
            ).fetchall()
            result = []
            for row in rows:
                d = dict(row)
                d["filters"] = json.loads(d["filters"])
                result.append(d)
            return result

    # ---------- seen gifts ----------

    def is_seen(self, gift_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_gifts WHERE gift_id = ?", (gift_id,)
            ).fetchone()
            return row is not None

    def mark_seen(self, gift_id: str):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO seen_gifts (gift_id) VALUES (?)", (gift_id,)
            )

    def cleanup_old_seen(self, keep_days: int = 7):
        with self._conn() as conn:
            conn.execute(
                "DELETE FROM seen_gifts WHERE seen_at < datetime('now', ?)",
                (f"-{keep_days} days",)
            )
