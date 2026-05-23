from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List

from .agent_executor import AgentExecutor
from .ai_label import build_ai_label_metadata


RECENT_MESSAGE_LIMIT = 10
SUMMARY_CHAR_LIMIT = 3000


class ConversationStore:
    def __init__(self, output_dir: Path):
        self.db_path = output_dir / "settings" / "conversations.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL DEFAULT '',
                    system_prompt TEXT NOT NULL DEFAULT '',
                    skills_json TEXT NOT NULL DEFAULT '[]',
                    model TEXT,
                    summary TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
                );

                CREATE TABLE IF NOT EXISTS response_cache (
                    cache_key TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    hit_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation_id_id
                    ON messages(conversation_id, id);
                """
            )
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(messages)").fetchall()
            }
            if "metadata_json" not in columns:
                conn.execute(
                    "ALTER TABLE messages ADD COLUMN metadata_json TEXT NOT NULL DEFAULT '{}'"
                )

    def ensure_conversation(
        self,
        conversation_id: str,
        *,
        system_prompt: str,
        skills: List[str],
        model: str | None,
    ) -> None:
        now = self._now()
        with self._connection() as conn:
            row = conn.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if row:
                conn.execute(
                    """
                    UPDATE conversations
                    SET system_prompt = ?, skills_json = ?, model = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (system_prompt, json.dumps(skills, ensure_ascii=False), model, now, conversation_id),
                )
                return

            conn.execute(
                """
                INSERT INTO conversations (
                    id, title, system_prompt, skills_json, model, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    "",
                    system_prompt,
                    json.dumps(skills, ensure_ascii=False),
                    model,
                    now,
                    now,
                ),
            )

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Dict[str, Any] | None = None,
    ) -> None:
        now = self._now()
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO messages (conversation_id, role, content, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    role,
                    content,
                    json.dumps(metadata or {}, ensure_ascii=False),
                    now,
                ),
            )
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )

    def get_messages(self, conversation_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connection() as conn:
            rows = conn.execute(
                """
                SELECT role, content, metadata_json, created_at
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (conversation_id, limit),
            ).fetchall()
        messages: List[Dict[str, Any]] = []
        for row in reversed(rows):
            messages.append(
                {
                    "role": row["role"],
                    "content": row["content"],
                    "metadata": self._parse_metadata(row["metadata_json"]),
                    "created_at": row["created_at"],
                }
            )
        return messages

    def build_model_messages(self, conversation_id: str) -> List[Dict[str, str]]:
        summary = self._get_summary(conversation_id)
        recent = self.get_messages(conversation_id, RECENT_MESSAGE_LIMIT)
        messages: List[Dict[str, str]] = []
        if summary:
            messages.append(
                {
                    "role": "system",
                    "content": f"Earlier conversation summary:\n{summary}",
                }
            )
        messages.extend({"role": msg["role"], "content": msg["content"]} for msg in recent)
        return messages

    def maybe_compact(self, conversation_id: str) -> None:
        messages = self.get_messages(conversation_id, 1000)
        if len(messages) <= RECENT_MESSAGE_LIMIT * 2:
            return

        older = messages[: -RECENT_MESSAGE_LIMIT]
        compact_lines = []
        for msg in older[-24:]:
            content = " ".join(msg["content"].split())
            if len(content) > 180:
                content = f"{content[:180]}..."
            compact_lines.append(f"{msg['role']}: {content}")

        summary = "\n".join(compact_lines)[-SUMMARY_CHAR_LIMIT:]
        with self._connection() as conn:
            conn.execute(
                "UPDATE conversations SET summary = ?, updated_at = ? WHERE id = ?",
                (summary, self._now(), conversation_id),
            )

    def get_cached_response(
        self,
        *,
        model: str | None,
        system_prompt: str,
        skills: List[str],
        user_content: str,
        context_messages: List[Dict[str, str]],
    ) -> str | None:
        cache_key = self._cache_key(
            model=model,
            system_prompt=system_prompt,
            skills=skills,
            user_content=user_content,
            context_messages=context_messages,
        )
        with self._connection() as conn:
            row = conn.execute(
                "SELECT content FROM response_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
            if not row:
                return None
            conn.execute(
                """
                UPDATE response_cache
                SET hit_count = hit_count + 1, updated_at = ?
                WHERE cache_key = ?
                """,
                (self._now(), cache_key),
            )
            return str(row["content"])

    def save_cached_response(
        self,
        *,
        model: str | None,
        system_prompt: str,
        skills: List[str],
        user_content: str,
        context_messages: List[Dict[str, str]],
        content: str,
    ) -> None:
        cache_key = self._cache_key(
            model=model,
            system_prompt=system_prompt,
            skills=skills,
            user_content=user_content,
            context_messages=context_messages,
        )
        now = self._now()
        with self._connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO response_cache (
                    cache_key, content, hit_count, created_at, updated_at
                )
                VALUES (
                    ?,
                    ?,
                    COALESCE((SELECT hit_count FROM response_cache WHERE cache_key = ?), 0),
                    COALESCE((SELECT created_at FROM response_cache WHERE cache_key = ?), ?),
                    ?
                )
                """,
                (cache_key, content, cache_key, cache_key, now, now),
            )

    def send_message(
        self,
        *,
        conversation_id: str,
        content: str,
        system_prompt: str,
        skills: List[str],
        model: str | None,
        executor: AgentExecutor,
    ) -> Dict[str, Any]:
        self.ensure_conversation(
            conversation_id,
            system_prompt=system_prompt,
            skills=skills,
            model=model,
        )
        context_messages = self.build_model_messages(conversation_id)
        cached = self.get_cached_response(
            model=model,
            system_prompt=system_prompt,
            skills=skills,
            user_content=content,
            context_messages=context_messages,
        )
        self.add_message(conversation_id, "user", content)

        if cached is not None:
            assistant_content = cached
            cache_hit = True
        else:
            assistant_content = executor.chat(
                messages=[*context_messages, {"role": "user", "content": content}],
                system_prompt=system_prompt,
                skills=skills,
                model_override=model,
            )
            cache_hit = False
            self.save_cached_response(
                model=model,
                system_prompt=system_prompt,
                skills=skills,
                user_content=content,
                context_messages=context_messages,
                content=assistant_content,
            )

        assistant_metadata = build_ai_label_metadata(
            content=assistant_content,
            model=model or "",
            content_id=f"{conversation_id}:assistant",
        )
        assistant_metadata["conversation_id"] = conversation_id
        assistant_metadata["cache_hit"] = cache_hit
        assistant_metadata["skills"] = skills
        self.add_message(
            conversation_id,
            "assistant",
            assistant_content,
            metadata=assistant_metadata,
        )
        self.maybe_compact(conversation_id)

        return {
            "content": assistant_content,
            "cache_hit": cache_hit,
            "conversation_id": conversation_id,
        }

    def _get_summary(self, conversation_id: str) -> str:
        with self._connection() as conn:
            row = conn.execute(
                "SELECT summary FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
        return str(row["summary"]) if row and row["summary"] else ""

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _parse_metadata(raw: str) -> Dict[str, Any]:
        try:
            value = json.loads(raw or "{}")
        except json.JSONDecodeError:
            return {}
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _cache_key(
        *,
        model: str | None,
        system_prompt: str,
        skills: List[str],
        user_content: str,
        context_messages: List[Dict[str, str]],
    ) -> str:
        payload = {
            "model": model,
            "system_prompt": system_prompt,
            "skills": sorted(skills),
            "user_content": " ".join(user_content.split()),
            "context_messages": context_messages,
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
