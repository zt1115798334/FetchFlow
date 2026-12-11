from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fetchflow.core.models import DownloadTask


class TaskRepository:
    def __init__(self, database_path: str | Path):
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS download_tasks (
                    id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save(self, task: DownloadTask) -> None:
        payload = json.dumps(task.to_record(), ensure_ascii=False)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO download_tasks(id, payload, created_at)
                VALUES(?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    payload=excluded.payload,
                    created_at=excluded.created_at
                """,
                (task.id, payload, task.created_at),
            )

    def save_many(self, tasks: list[DownloadTask]) -> None:
        with self._connect() as connection:
            connection.executemany(
                """
                INSERT INTO download_tasks(id, payload, created_at)
                VALUES(?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    payload=excluded.payload,
                    created_at=excluded.created_at
                """,
                [
                    (task.id, json.dumps(task.to_record(), ensure_ascii=False), task.created_at)
                    for task in tasks
                ],
            )

    def load_all(self) -> list[DownloadTask]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM download_tasks ORDER BY created_at"
            ).fetchall()
        result: list[DownloadTask] = []
        for row in rows:
            try:
                result.append(DownloadTask.from_record(json.loads(row["payload"])))
            except (TypeError, ValueError, KeyError):
                continue
        return result

    def delete(self, task_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM download_tasks WHERE id = ?", (task_id,))

    def clear_completed(self) -> None:
        with self._connect() as connection:
            rows = connection.execute("SELECT id, payload FROM download_tasks").fetchall()
            ids = []
            for row in rows:
                try:
                    if json.loads(row["payload"]).get("status") == "completed":
                        ids.append((row["id"],))
                except (TypeError, ValueError):
                    continue
            connection.executemany("DELETE FROM download_tasks WHERE id = ?", ids)
