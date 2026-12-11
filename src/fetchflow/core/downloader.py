from __future__ import annotations

import os
import time
from pathlib import Path

import requests
from PySide6.QtCore import QThread, Signal

from fetchflow.core.models import DownloadTask


class DownloadWorker(QThread):
    progress = Signal(str, int, object, float)
    state_changed = Signal(str, str, str)
    completed = Signal(str, str, str)

    def __init__(self, task: DownloadTask, retries: int = 3, parent=None):
        super().__init__(parent)
        self.task = task
        self.retries = max(1, retries)
        self._pause_requested = False
        self._cancel_requested = False

    def request_pause(self) -> None:
        self._pause_requested = True

    def request_resume(self) -> None:
        self._pause_requested = False

    def request_cancel(self) -> None:
        self._cancel_requested = True

    def _should_stop(self) -> bool:
        return self._pause_requested or self._cancel_requested

    def _download_once(self, session: requests.Session) -> str:
        target = Path(self.task.target_path)
        part = Path(self.task.part_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        if target.exists():
            raise FileExistsError(f"目标文件已存在：{target}。为避免覆盖，请先移走或删除原文件。")

        existing = part.stat().st_size if part.exists() else 0
        headers = dict(self.task.headers)
        headers.setdefault("Accept-Encoding", "identity")
        if existing:
            headers["Range"] = f"bytes={existing}-"

        with session.get(
            self.task.url,
            headers=headers,
            stream=True,
            allow_redirects=True,
            timeout=(20, 8),
        ) as response:
            if response.status_code == 416:
                content_range = response.headers.get("Content-Range", "")
                if content_range.startswith("bytes */"):
                    try:
                        expected = int(content_range.rsplit("/", 1)[1])
                    except ValueError:
                        expected = -1
                    if expected >= 0 and existing == expected:
                        if target.exists():
                            raise FileExistsError(f"目标文件已存在：{target}")
                        os.replace(part, target)
                        return "completed"
                part.unlink(missing_ok=True)
                raise requests.HTTPError("服务器拒绝 Range 请求，已清理不匹配的临时文件")

            response.raise_for_status()

            if existing and response.status_code == 206:
                content_range = response.headers.get("Content-Range", "")
                if not content_range.startswith(f"bytes {existing}-"):
                    part.unlink(missing_ok=True)
                    raise requests.HTTPError("服务器返回的 Content-Range 与本地临时文件不匹配")
                mode = "ab"
                downloaded = existing
            else:
                mode = "wb"
                downloaded = 0

            content_range = response.headers.get("Content-Range", "")
            total: int | None = None
            if "/" in content_range:
                tail = content_range.rsplit("/", 1)[1]
                if tail.isdigit():
                    total = int(tail)
            if total is None:
                length = response.headers.get("Content-Length")
                if length and length.isdigit():
                    total = downloaded + int(length)

            last_tick = time.monotonic()
            last_bytes = downloaded

            with part.open(mode) as output:
                for chunk in response.iter_content(chunk_size=256 * 1024):
                    if self._cancel_requested or self._pause_requested:
                        output.flush()
                        self.progress.emit(self.task.id, downloaded, total, 0.0)
                        return "cancelled" if self._cancel_requested else "paused"
                    if not chunk:
                        continue
                    output.write(chunk)
                    downloaded += len(chunk)

                    now = time.monotonic()
                    if now - last_tick >= 0.35:
                        speed = (downloaded - last_bytes) / max(now - last_tick, 0.001)
                        self.progress.emit(self.task.id, downloaded, total, speed)
                        last_tick = now
                        last_bytes = downloaded

            if total is not None and downloaded != total:
                raise IOError(
                    f"文件长度不完整：已接收 {downloaded} 字节，预期 {total} 字节"
                )

            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" in content_type and downloaded < 1024 * 1024:
                sample = part.read_bytes()[:512].lower()
                if b"<html" in sample or b"<!doctype html" in sample:
                    part.unlink(missing_ok=True)
                    raise IOError("服务器返回了 HTML 页面，可能是链接失效或需要重新授权")

        if target.exists():
            raise FileExistsError(f"目标文件已存在：{target}")
        os.replace(part, target)
        self.progress.emit(self.task.id, downloaded, total, 0.0)
        return "completed"

    def run(self) -> None:
        target = Path(self.task.target_path)
        if target.exists():
            self.completed.emit(
                self.task.id,
                "failed",
                f"目标文件已存在：{target}。为避免覆盖，请先移走或删除原文件。",
            )
            return

        session = requests.Session()
        session.headers.setdefault("User-Agent", "FetchFlow/0.1.0")

        try:
            for attempt in range(1, self.retries + 1):
                if self._cancel_requested:
                    self.completed.emit(self.task.id, "cancelled", "")
                    return
                if self._pause_requested:
                    self.completed.emit(self.task.id, "paused", "")
                    return

                self.state_changed.emit(
                    self.task.id,
                    "downloading",
                    f"尝试 {attempt}/{self.retries}",
                )

                try:
                    result = self._download_once(session)
                    if result in {"paused", "cancelled"}:
                        self.completed.emit(self.task.id, result, "")
                        return
                    self.completed.emit(self.task.id, "completed", "")
                    return
                except Exception as exc:
                    if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                        raise
                    last_error = str(exc)
                    if self._cancel_requested:
                        self.completed.emit(self.task.id, "cancelled", "")
                        return
                    if self._pause_requested:
                        self.completed.emit(self.task.id, "paused", "")
                        return
                    if attempt < self.retries:
                        self.state_changed.emit(
                            self.task.id,
                            "retrying",
                            f"{last_error}；{attempt * 2}s 后重试",
                        )
                        for _ in range(attempt * 20):
                            if self._should_stop():
                                break
                            time.sleep(0.1)
                    else:
                        self.completed.emit(self.task.id, "failed", last_error)
                        return
        finally:
            session.close()
