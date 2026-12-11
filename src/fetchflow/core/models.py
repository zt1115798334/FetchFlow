from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any
import uuid


@dataclass
class DownloadTask:
    url: str
    filename: str
    directory: str
    headers: dict[str, str] = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: str = "queued"
    downloaded: int = 0
    total: int | None = None
    speed: float = 0.0
    error: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @property
    def target_path(self) -> str:
        from pathlib import Path
        return str(Path(self.directory) / self.filename)

    @property
    def part_path(self) -> str:
        return self.target_path + ".part"

    @property
    def progress(self) -> float | None:
        if self.total is None or self.total <= 0:
            return None
        return min(100.0, self.downloaded * 100.0 / self.total)

    def to_record(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "DownloadTask":
        allowed = {item.name for item in cls.__dataclass_fields__.values()}
        values = {key: value for key, value in record.items() if key in allowed}
        task = cls(**values)
        # Queued/running tasks from a previous process require explicit user resume.
        if task.status in {"queued", "downloading", "pausing", "cancelling", "retrying"}:
            task.status = "paused"
        if task.status == "completed":
            task.speed = 0.0
        return task
