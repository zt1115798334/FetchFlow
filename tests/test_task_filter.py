from fetchflow.core.models import DownloadTask
from fetchflow.ui.task_filter import filter_tasks


def make_task(filename: str, status: str = "queued", url: str = "") -> DownloadTask:
    task = DownloadTask(
        url=url or f"https://example.test/{filename}",
        filename=filename,
        directory="C:/Downloads",
    )
    task.status = status
    return task


def test_filter_by_status():
    tasks = [
        make_task("one.zip", "completed"),
        make_task("two.zip", "failed"),
        make_task("three.zip", "queued"),
    ]

    assert [task.filename for task in filter_tasks(tasks, status="failed")] == ["two.zip"]


def test_search_is_case_insensitive_and_checks_multiple_fields():
    tasks = [
        make_task("Report.ZIP", url="https://cdn.test/a"),
        make_task("photo.jpg", url="https://cdn.test/Report-image"),
    ]

    assert [task.filename for task in filter_tasks(tasks, "report")] == [
        "Report.ZIP", "photo.jpg"
    ]


def test_filters_can_be_combined_without_mutating_tasks():
    tasks = [
        make_task("a.zip", "completed"),
        make_task("b.zip", "failed"),
        make_task("c.zip", "failed"),
    ]

    result = filter_tasks(tasks, "c.zip", "failed")

    assert [task.filename for task in result] == ["c.zip"]
    assert len(tasks) == 3


def test_empty_query_and_all_status_returns_original_order():
    tasks = [make_task("b.zip"), make_task("a.zip")]

    assert filter_tasks(tasks, "  ", "all") == tasks
