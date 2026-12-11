from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QLabel, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QSpinBox, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from fetchflow.core.database import TaskRepository
from fetchflow.core.downloader import DownloadWorker
from fetchflow.core.models import DownloadTask
from fetchflow.ui.add_tasks_dialog import AddTasksDialog


class MainWindow(QMainWindow):
    HEADERS = ["文件名", "状态", "进度", "已下载", "总大小", "速度", "剩余时间", "下载目录"]

    def __init__(self, repository: TaskRepository, default_directory: str):
        super().__init__()
        self.repository = repository
        self.default_directory = default_directory
        self.tasks: list[DownloadTask] = repository.load_all()
        self.workers: dict[str, DownloadWorker] = {}
        self.max_workers = 5
        self.queue_enabled = False

        # Reconcile persisted state with files left on disk after an earlier run.
        for task in self.tasks:
            target = Path(task.target_path)
            part = Path(task.part_path)
            if target.exists():
                task.status = "completed"
                task.downloaded = target.stat().st_size
                task.total = task.downloaded
                task.speed = 0.0
            elif part.exists():
                task.downloaded = part.stat().st_size
                task.speed = 0.0
            self.repository.save(task)

        self.setWindowTitle("FetchFlow — 智能批量下载管理器")
        self.resize(1180, 680)
        self._build_ui()
        self._refresh_table()

        self.scheduler = QTimer(self)
        self.scheduler.setInterval(250)
        self.scheduler.timeout.connect(self._pump_queue)
        self.scheduler.start()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        toolbar = QHBoxLayout()
        self.add_button = QPushButton("添加任务")
        self.start_button = QPushButton("开始全部")
        self.pause_button = QPushButton("暂停")
        self.resume_button = QPushButton("继续")
        self.cancel_button = QPushButton("取消")
        self.retry_button = QPushButton("重试失败")
        self.remove_button = QPushButton("移除任务")

        for button in (
            self.add_button, self.start_button, self.pause_button,
            self.resume_button, self.cancel_button, self.retry_button,
            self.remove_button,
        ):
            toolbar.addWidget(button)

        toolbar.addStretch(1)
        toolbar.addWidget(QLabel("最大并发："))
        self.concurrency = QSpinBox()
        self.concurrency.setRange(1, 32)
        self.concurrency.setValue(self.max_workers)
        self.concurrency.valueChanged.connect(self._set_concurrency)
        toolbar.addWidget(self.concurrency)
        root.addLayout(toolbar)

        self.table = QTableWidget(0, len(self.HEADERS))
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(False)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setMinimumSectionSize(85)
        root.addWidget(self.table, 1)

        bottom = QHBoxLayout()
        self.summary = QLabel("就绪")
        self.overall = QProgressBar()
        self.overall.setRange(0, 100)
        self.overall.setValue(0)
        self.overall.setFormat("总体进度 %p%")
        self.overall.setMaximumWidth(260)
        bottom.addWidget(self.summary, 1)
        bottom.addWidget(self.overall)
        root.addLayout(bottom)

        self.add_button.clicked.connect(self._add_tasks)
        self.start_button.clicked.connect(self._start_all)
        self.pause_button.clicked.connect(self._pause_selected)
        self.resume_button.clicked.connect(self._resume_selected)
        self.cancel_button.clicked.connect(self._cancel_selected)
        self.retry_button.clicked.connect(self._retry_failed)
        self.remove_button.clicked.connect(self._remove_selected)

        self.statusBar().showMessage("就绪 — 将 curl 命令粘贴到“添加任务”")

    def _set_concurrency(self, value: int) -> None:
        self.max_workers = value
        self._pump_queue()

    def _selected_tasks(self) -> list[DownloadTask]:
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        return [self.tasks[row] for row in rows if 0 <= row < len(self.tasks)]

    def _add_tasks(self) -> None:
        dialog = AddTasksDialog(self.default_directory, self)
        if dialog.exec() != AddTasksDialog.DialogCode.Accepted:
            return

        existing = {
            (task.directory.casefold(), task.filename.casefold())
            for task in self.tasks
        }
        added = 0
        duplicates = []
        for task in dialog.tasks:
            key = (task.directory.casefold(), task.filename.casefold())
            if key in existing:
                duplicates.append(task.filename)
                continue
            existing.add(key)
            target = Path(task.target_path)
            if target.exists():
                duplicates.append(f"{task.filename}（目标文件已存在，未添加）")
                continue
            self.tasks.append(task)
            self.repository.save(task)
            added += 1

        self._refresh_table()
        message = f"已添加 {added} 个任务。"
        if duplicates:
            message += "\n以下任务已跳过：\n" + "\n".join(duplicates[:12])
        QMessageBox.information(self, "添加任务", message)

    def _start_all(self) -> None:
        self.queue_enabled = True
        for task in self.tasks:
            if task.status in {"queued", "paused"}:
                task.status = "queued"
                self.repository.save(task)
        self._refresh_table()
        self._pump_queue()

    def _pause_selected(self) -> None:
        for task in self._selected_tasks():
            worker = self.workers.get(task.id)
            if worker:
                worker.request_pause()
            elif task.status == "queued":
                task.status = "paused"
                self.repository.save(task)
        self._refresh_table()

    def _resume_selected(self) -> None:
        selected = self._selected_tasks()
        resumed = False
        for task in selected:
            if task.status in {"paused", "failed", "cancelled"}:
                task.status = "queued"
                task.error = ""
                self.repository.save(task)
                resumed = True
        if resumed:
            self.queue_enabled = True
        self._refresh_table()
        self._pump_queue()

    def _cancel_selected(self) -> None:
        for task in self._selected_tasks():
            worker = self.workers.get(task.id)
            if worker:
                worker.request_cancel()
            elif task.status in {"queued", "paused", "failed"}:
                task.status = "cancelled"
                task.speed = 0
                self.repository.save(task)
        self._refresh_table()

    def _retry_failed(self) -> None:
        retried = False
        for task in self.tasks:
            if task.status == "failed":
                task.status = "queued"
                task.error = ""
                self.repository.save(task)
                retried = True
        if retried:
            self.queue_enabled = True
        self._pump_queue()
        self._refresh_table()

    def _remove_selected(self) -> None:
        selected = self._selected_tasks()
        if not selected:
            return
        active = [task.filename for task in selected if task.id in self.workers]
        if active:
            QMessageBox.warning(
                self, "无法移除", "请先取消或暂停正在运行的任务，再移除它们。"
            )
            return
        answer = QMessageBox.question(
            self, "确认移除", f"确定从任务列表移除 {len(selected)} 个任务吗？\n不会删除已下载文件或 .part 临时文件。"
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        ids = {task.id for task in selected}
        self.tasks = [task for task in self.tasks if task.id not in ids]
        for task_id in ids:
            self.repository.delete(task_id)
        self._refresh_table()

    def _pump_queue(self) -> None:
        if not self.queue_enabled:
            return
        active_count = len(self.workers)
        if active_count >= self.max_workers:
            return

        launched = False
        for task in self.tasks:
            if active_count >= self.max_workers:
                break
            if task.status != "queued" or task.id in self.workers:
                continue

            worker = DownloadWorker(task, retries=3, parent=self)
            worker.progress.connect(self._on_progress)
            worker.state_changed.connect(self._on_state_changed)
            worker.completed.connect(self._on_completed)
            worker.finished.connect(self._on_worker_finished)
            self.workers[task.id] = worker
            task.status = "downloading"
            task.error = ""
            self.repository.save(task)
            worker.start()
            active_count += 1
            launched = True

        if launched:
            self._refresh_table()
        elif not any(task.status == "queued" for task in self.tasks) and not self.workers:
            self.queue_enabled = False

    def _on_progress(self, task_id: str, downloaded: int, total: object, speed: float) -> None:
        task = self._find_task(task_id)
        if not task:
            return
        task.downloaded = downloaded
        task.total = total if isinstance(total, int) else None
        task.speed = speed
        self._refresh_table()

    def _on_state_changed(self, task_id: str, status: str, detail: str) -> None:
        task = self._find_task(task_id)
        if not task:
            return
        if status == "downloading":
            task.status = "downloading"
        elif status == "retrying":
            task.status = "retrying"
            task.error = detail
        self.repository.save(task)
        self._refresh_table()

    def _on_completed(self, task_id: str, status: str, error: str) -> None:
        task = self._find_task(task_id)
        if task:
            task.status = status
            task.speed = 0.0
            task.error = error
            if status == "completed":
                try:
                    task.downloaded = Path(task.target_path).stat().st_size
                    task.total = task.downloaded
                except OSError:
                    pass
            self.repository.save(task)
        self._refresh_table()

    def _on_worker_finished(self) -> None:
        worker = self.sender()
        if not isinstance(worker, DownloadWorker):
            return
        self.workers.pop(worker.task.id, None)
        worker.deleteLater()
        self._refresh_table()
        QTimer.singleShot(0, self._pump_queue)

    def _find_task(self, task_id: str) -> DownloadTask | None:
        return next((task for task in self.tasks if task.id == task_id), None)

    @staticmethod
    def _size(value: int | None) -> str:
        if value is None:
            return "—"
        amount = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024:
                return f"{amount:.1f} {unit}"
            amount /= 1024
        return f"{amount:.1f} PB"

    @staticmethod
    def _eta(task: DownloadTask) -> str:
        if task.total is None or task.speed <= 0:
            return "—"
        seconds = max(0, int((task.total - task.downloaded) / task.speed))
        minutes, seconds = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"

    def _refresh_table(self) -> None:
        selected_ids = {task.id for task in self._selected_tasks()} if self.table.rowCount() else set()
        self.table.setRowCount(len(self.tasks))

        completed = 0
        total_known = 0
        downloaded_known = 0
        active_speed = 0.0

        for row, task in enumerate(self.tasks):
            if task.status == "completed":
                completed += 1
            if task.total:
                total_known += task.total
                downloaded_known += min(task.downloaded, task.total)
            if task.status in {"downloading", "retrying"}:
                active_speed += task.speed

            progress = "—" if task.progress is None else f"{task.progress:.1f}%"
            values = [
                task.filename,
                self._status_label(task.status),
                progress,
                self._size(task.downloaded),
                self._size(task.total),
                f"{self._size(int(task.speed))}/s" if task.speed > 0 else "—",
                self._eta(task),
                task.directory,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in {1, 2, 3, 4, 5, 6}:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if column == 0 and task.error:
                    item.setToolTip(task.error)
                self.table.setItem(row, column, item)
            if task.id in selected_ids:
                self.table.selectRow(row)

        if total_known:
            self.overall.setValue(int(min(100, downloaded_known * 100 / total_known)))
        else:
            self.overall.setValue(100 if self.tasks and completed == len(self.tasks) else 0)

        self.summary.setText(
            f"任务 {len(self.tasks)}  |  完成 {completed}  |  "
            f"活动速度 {self._size(int(active_speed))}/s"
        )

    @staticmethod
    def _status_label(status: str) -> str:
        return {
            "queued": "等待中",
            "downloading": "下载中",
            "retrying": "重试中",
            "paused": "已暂停",
            "cancelled": "已取消",
            "completed": "已完成",
            "failed": "失败",
        }.get(status, status)

    def closeEvent(self, event) -> None:
        self.scheduler.stop()
        self.queue_enabled = False
        active = list(self.workers.values())
        for worker in active:
            worker.request_pause()
        # Wait for network workers to release their files before the window is destroyed.
        for worker in active:
            worker.wait()
        for task in self.tasks:
            if task.status in {"downloading", "retrying", "queued"}:
                task.status = "paused"
                task.speed = 0
            self.repository.save(task)
        event.accept()
