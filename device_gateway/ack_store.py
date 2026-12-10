"""Durable queue for device ACKs received while the backend is unavailable."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID


@dataclass(frozen=True, slots=True)
class PendingAck:
    command_id: UUID
    device_id: UUID
    ok: bool


class SQLiteAckStore:
    def __init__(self, path: str) -> None:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS pending_ack (
                command_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                ok INTEGER NOT NULL CHECK (ok IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        self._db.commit()

    def enqueue(self, ack: PendingAck) -> None:
        existing = self._db.execute(
            "SELECT device_id, ok FROM pending_ack WHERE command_id = ?",
            (str(ack.command_id),),
        ).fetchone()
        if existing is not None:
            if existing != (str(ack.device_id), int(ack.ok)):
                raise ValueError(f"conflicting ACK identity or result for command {ack.command_id}")
            return
        self._db.execute(
            "INSERT INTO pending_ack(command_id, device_id, ok) VALUES (?, ?, ?)",
            (str(ack.command_id), str(ack.device_id), int(ack.ok)),
        )
        self._db.commit()

    def pending(self, limit: int = 100) -> list[PendingAck]:
        rows = self._db.execute(
            "SELECT command_id, device_id, ok FROM pending_ack ORDER BY created_at, command_id LIMIT ?",
            (max(1, min(limit, 1000)),),
        ).fetchall()
        return [PendingAck(UUID(row[0]), UUID(row[1]), bool(row[2])) for row in rows]

    def delete(self, command_id: UUID) -> None:
        self._db.execute("DELETE FROM pending_ack WHERE command_id = ?", (str(command_id),))
        self._db.commit()

    def close(self) -> None:
        self._db.close()
