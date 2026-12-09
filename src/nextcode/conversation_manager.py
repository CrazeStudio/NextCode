"""Conversation persistence with automatic 3-month cleanup."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

from .config import CONFIG_DIR


THREE_MONTHS_SECONDS = 90 * 24 * 60 * 60


class ConversationManager:
    """SQLite-backed conversation store with TTL cleanup."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or CONFIG_DIR / "conversations.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        self.cleanup_old_conversations()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id           TEXT PRIMARY KEY,
                title        TEXT NOT NULL DEFAULT 'New Conversation',
                created_at   REAL NOT NULL,
                updated_at   REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role           TEXT NOT NULL,
                content        TEXT NOT NULL,
                created_at     REAL NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_messages_conv
                ON messages(conversation_id);
            CREATE INDEX IF NOT EXISTS idx_conversations_updated
                ON conversations(updated_at);
            """
        )
        self._conn.commit()

    def list_conversations(self) -> list[dict[str, Any]]:
        cur = self._conn.execute(
            """
            SELECT id, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            """
        )
        return [dict(r) for r in cur.fetchall()]

    def get_conversation(self, conv_id: str) -> Optional[dict[str, Any]]:
        cur = self._conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conv_id,)
        )
        row = cur.fetchone()
        if not row:
            return None
        conv = dict(row)
        mcur = self._conn.execute(
            """
            SELECT role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conv_id,),
        )
        conv["messages"] = [dict(m) for m in mcur.fetchall()]
        return conv

    def create_conversation(self, title: str = "New Conversation") -> str:
        import uuid

        conv_id = uuid.uuid4().hex
        now = time.time()
        self._conn.execute(
            "INSERT INTO conversations (id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (conv_id, title, now, now),
        )
        self._conn.commit()
        return conv_id

    def add_message(
        self,
        conv_id: str,
        role: str,
        content: str,
        title: Optional[str] = None,
    ) -> None:
        now = time.time()
        self._conn.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at) "
            "VALUES (?, ?, ?, ?)",
            (conv_id, role, content, now),
        )
        if title:
            self._conn.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, now, conv_id),
            )
        else:
            self._conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conv_id),
            )
        self._conn.commit()

    def delete_conversation(self, conv_id: str) -> None:
        self._conn.execute(
            "DELETE FROM conversations WHERE id = ?", (conv_id,)
        )
        self._conn.commit()

    def cleanup_old_conversations(self, max_age_seconds: int = THREE_MONTHS_SECONDS) -> int:
        """Delete conversations not updated within max_age_seconds (default 3 months)."""
        cutoff = time.time() - max_age_seconds
        cur = self._conn.execute(
            "SELECT id FROM conversations WHERE updated_at < ?", (cutoff,)
        )
        old_ids = [r[0] for r in cur.fetchall()]
        for cid in old_ids:
            self.delete_conversation(cid)
        if old_ids:
            self._conn.commit()
        return len(old_ids)

    def close(self) -> None:
        self._conn.close()
