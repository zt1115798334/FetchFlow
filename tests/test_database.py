from pathlib import Path

from fetchflow.core.database import TaskRepository
from fetchflow.core.models import DownloadTask


def test_task_round_trip_and_restart_state(tmp_path: Path):
    repository = TaskRepository(tmp_path / "fetchflow.db")
    task = DownloadTask(
        url="https://example.com/file.bin",
        filename="file.bin",
        directory=str(tmp_path),
        status="downloading",
        downloaded=128,
        total=1024,
    )
    repository.save(task)

    loaded = repository.load_all()

    assert len(loaded) == 1
    assert loaded[0].id == task.id
    assert loaded[0].downloaded == 128
    assert loaded[0].status == "paused"


def test_delete_task(tmp_path: Path):
    repository = TaskRepository(tmp_path / "fetchflow.db")
    task = DownloadTask(
        url="https://example.com/file.bin",
        filename="file.bin",
        directory=str(tmp_path),
    )
    repository.save(task)
    repository.delete(task.id)

    assert repository.load_all() == []
