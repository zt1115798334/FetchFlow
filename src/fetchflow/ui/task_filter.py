from __future__ import annotations

from collections.abc import Iterable

from fetchflow.core.models import DownloadTask


def filter_tasks(
    tasks: Iterable[DownloadTask],
    query: str = "",
    status: str | None = "all",
) -> list[DownloadTask]:
    """Filter tasks without mutating the source collection.

    Search is case-insensitive and checks filename, URL, destination directory,
    and the last error message. The status value is an internal task status or
    "all".
    """
    needle = query.strip().casefold()
    wanted_status = status or "all"
    result: list[DownloadTask] = []
    for task in tasks:
        if wanted_status != "all" and task.status != wanted_status:
            continue
        if needle:
            searchable = " ".join(
                (task.filename, task.url, task.directory, task.error)
            ).casefold()
            if needle not in searchable:
                continue
        result.append(task)
    return result
