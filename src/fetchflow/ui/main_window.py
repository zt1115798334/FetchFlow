from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QComboBox, QLineEdit, QMessageBox, QProgressBar, QPushButton, QSpinBox,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from fetchflow.core.database import TaskRepository
from fetchflow.core.downloader import DownloadWorker
from fetchflow.core.models import DownloadTask
from fetchflow.ui.add_tasks_dialog import AddTasksDialog
from fetchflow.ui.task_filter import filter_tasks


class MainWindow(QMainWindow):
    HEADERS = ["文件 / 资源", "状态", "下载进度", "已下载", "文件大小", "实时速度", "剩余时间", "保存位置"]

    def __init__(self, repository: TaskRepository, default_directory: str):
        super().__init__()
        self.repository = repository
        self.default_directory = default_directory
        self.tasks: list[DownloadTask] = repository.load_all()
        self.workers: dict[str, DownloadWorker] = {}
        self.max_workers = 5
        self.queue_enabled = False

        for task in self.tasks:
            target, part = Path(task.target_path), Path(task.part_path)
            if target.exists():
                task.status = "completed"
                task.downloaded = target.stat().st_size
                task.total = task.downloaded
                task.speed = 0.0
            elif part.exists():
                task.downloaded = part.stat().st_size
                task.speed = 0.0
            self.repository.save(task)

        self.setWindowTitle("FetchFlow 0.2.0")
        self.setMinimumSize(1050, 700)
        self.resize(1440, 900)
        self._build_ui()
        self._refresh_table()

        self.scheduler = QTimer(self)
        self.scheduler.setInterval(250)
        self.scheduler.timeout.connect(self._pump_queue)
        self.scheduler.start()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(18, 18, 18, 14)
        root.setSpacing(16)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(208)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 20, 16, 16)
        side.setSpacing(10)

        brand_row = QHBoxLayout()
        mark = QLabel("F")
        mark.setObjectName("BrandMark")
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand = QLabel("FetchFlow")
        brand.setObjectName("Brand")
        brand_row.addWidget(mark)
        brand_row.addSpacing(9)
        brand_row.addWidget(brand)
        brand_row.addStretch(1)
        side.addLayout(brand_row)
        side.addSpacing(28)

        eyebrow = QLabel("WORKSPACE")
        eyebrow.setObjectName("Eyebrow")
        side.addWidget(eyebrow)
        self.nav_download = QPushButton("◈   下载工作台")
        self.nav_download.setObjectName("SidebarItem")
        self.nav_download.setCheckable(True)
        self.nav_download.setChecked(True)
        side.addWidget(self.nav_download)
        side.addStretch(1)

        side_status = QFrame()
        side_status.setObjectName("Panel")
        status_layout = QVBoxLayout(side_status)
        status_layout.setContentsMargins(13, 13, 13, 13)
        status_label = QLabel("SYSTEM STATUS")
        status_label.setObjectName("Eyebrow")
        online = QLabel("●  本地引擎就绪")
        online.setStyleSheet("color:#8BD6A6;font-weight:700;")
        side_hint = QLabel("任务数据保存在本机\nSQLite · Local Storage")
        side_hint.setObjectName("SectionHint")
        status_layout.addWidget(status_label)
        status_layout.addSpacing(5)
        status_layout.addWidget(online)
        status_layout.addWidget(side_hint)
        side.addWidget(side_status)
        version = QLabel("FETCHFLOW  /  0.2.0")
        version.setObjectName("Eyebrow")
        side.addWidget(version)
        root.addWidget(sidebar)

        content = QVBoxLayout()
        content.setSpacing(15)
        root.addLayout(content, 1)

        header = QHBoxLayout()
        title_block = QVBoxLayout()
        title = QLabel("下载工作台")
        title.setObjectName("PageTitle")
        subtitle = QLabel("把分散的下载任务，整理成清晰、有序的工作流。")
        subtitle.setObjectName("PageSubtitle")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header.addLayout(title_block)
        header.addStretch(1)
        self.engine_pill = QLabel("●  下载引擎待命")
        self.engine_pill.setObjectName("Pill")
        header.addWidget(self.engine_pill, 0, Qt.AlignmentFlag.AlignVCenter)
        content.addLayout(header)

        metrics = QHBoxLayout()
        metrics.setSpacing(12)
        self.metric_total, card = self._metric_card("TOTAL TASKS", "0", "当前任务总量")
        metrics.addWidget(card)
        self.metric_active, card = self._metric_card("IN PROGRESS", "0", "正在下载 / 重试")
        metrics.addWidget(card)
        self.metric_completed, card = self._metric_card("COMPLETED", "0", "已成功保存到本地")
        metrics.addWidget(card, 1)
        self.metric_failed, card = self._metric_card("NEEDS ATTENTION", "0", "失败任务", accent=True)
        metrics.addWidget(card)
        content.addLayout(metrics)

        panel = QFrame()
        panel.setObjectName("Panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(17, 16, 17, 14)
        panel_layout.setSpacing(12)

        section_head = QHBoxLayout()
        section_titles = QVBoxLayout()
        section_title = QLabel("任务列表")
        section_title.setObjectName("SectionTitle")
        section_hint = QLabel("管理下载队列、查看实时进度与文件状态")
        section_hint.setObjectName("SectionHint")
        section_titles.addWidget(section_title)
        section_titles.addWidget(section_hint)
        section_head.addLayout(section_titles)
        section_head.addStretch(1)
        self.queue_summary = QLabel("队列待命")
        self.queue_summary.setObjectName("Pill")
        section_head.addWidget(self.queue_summary, 0, Qt.AlignmentFlag.AlignVCenter)
        panel_layout.addLayout(section_head)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.add_button = QPushButton("+  添加下载")
        self.add_button.setObjectName("PrimaryButton")
        self.start_button = QPushButton("▶  开始全部")
        self.pause_button = QPushButton("Ⅱ  暂停")
        self.resume_button = QPushButton("继续")
        self.cancel_button = QPushButton("取消")
        self.retry_button = QPushButton("重试失败")
        self.remove_button = QPushButton("移除")
        self.remove_button.setObjectName("DangerButton")
        for button in (self.add_button, self.start_button, self.pause_button,
                       self.resume_button, self.cancel_button, self.retry_button,
                       self.remove_button):
            toolbar.addWidget(button)
        toolbar.addStretch(1)
        concurrency_label = QLabel("并发数")
        concurrency_label.setObjectName("SectionHint")
        toolbar.addWidget(concurrency_label)
        self.concurrency = QSpinBox()
        self.concurrency.setRange(1, 32)
        self.concurrency.setValue(self.max_workers)
        self.concurrency.setFixedWidth(70)
        toolbar.addWidget(self.concurrency)
        panel_layout.addLayout(toolbar)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(9)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索文件名、下载链接或保存路径…")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMinimumWidth(220)
        self.status_filter = QComboBox()
        self.status_filter.addItem("全部状态", "all")
        self.status_filter.addItem("等待中", "queued")
        self.status_filter.addItem("下载中", "downloading")
        self.status_filter.addItem("重试中", "retrying")
        self.status_filter.addItem("已暂停", "paused")
        self.status_filter.addItem("已完成", "completed")
        self.status_filter.addItem("下载失败", "failed")
        self.status_filter.addItem("已取消", "cancelled")
        self.status_filter.setMinimumWidth(130)
        self.filter_count = QLabel("显示全部任务")
        self.filter_count.setObjectName("SectionHint")
        filter_row.addWidget(self.search_edit, 1)
        filter_row.addWidget(self.status_filter)
        filter_row.addWidget(self.filter_count)
        panel_layout.addLayout(filter_row)

        self.table = QTableWidget(0, len(self.HEADERS))
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSortingEnabled(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(56)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setMinimumSectionSize(78)
        for column, width in enumerate((190, 88, 150, 100, 100, 110, 90)):
            self.table.setColumnWidth(column, width)
        panel_layout.addWidget(self.table, 1)
        self.empty_state = QLabel("暂无下载任务")
        self.empty_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_state.setMinimumHeight(120)
        self.empty_state.setStyleSheet("color:#7F8998;font-size:13px;")
        self.empty_state.hide()
        panel_layout.addWidget(self.empty_state, 1)

        footer = QHBoxLayout()
        self.summary = QLabel("等待添加任务")
        self.summary.setObjectName("SectionHint")
        self.overall = QProgressBar()
        self.overall.setRange(0, 100)
        self.overall.setValue(0)
        self.overall.setFormat("整体完成度  %p%")
        self.overall.setFixedWidth(230)
        footer.addWidget(self.summary, 1)
        footer.addWidget(self.overall)
        panel_layout.addLayout(footer)
        content.addWidget(panel, 1)

        self.add_button.clicked.connect(self._add_tasks)
        self.start_button.clicked.connect(self._start_all)
        self.pause_button.clicked.connect(self._pause_selected)
        self.resume_button.clicked.connect(self._resume_selected)
        self.cancel_button.clicked.connect(self._cancel_selected)
        self.retry_button.clicked.connect(self._retry_failed)
        self.remove_button.clicked.connect(self._remove_selected)
        self.concurrency.valueChanged.connect(self._set_concurrency)
        self.search_edit.textChanged.connect(self._refresh_table)
        self.status_filter.currentIndexChanged.connect(self._refresh_table)
        self.statusBar().showMessage("就绪  ·  下载任务和文件均保存在本机")

    def _metric_card(self, label: str, value: str, hint: str, accent: bool = False):
        card = QFrame()
        card.setObjectName("MetricCard")
        if accent:
            card.setProperty("accent", True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(4)
        name = QLabel(label)
        name.setObjectName("Eyebrow")
        number = QLabel(value)
        number.setObjectName("MetricValue")
        caption = QLabel(hint)
        caption.setObjectName("MetricHint")
        layout.addWidget(name)
        layout.addWidget(number)
        layout.addWidget(caption)
        return number, card

    def _set_concurrency(self, value: int) -> None:
        self.max_workers = value
        self._pump_queue()

    def _selected_tasks(self) -> list[DownloadTask]:
        selected_ids: set[str] = set()
        for index in self.table.selectionModel().selectedRows():
            item = self.table.item(index.row(), 0)
            if item:
                task_id = item.data(Qt.ItemDataRole.UserRole)
                if task_id:
                    selected_ids.add(str(task_id))
        return [task for task in self.tasks if task.id in selected_ids]

    def _add_tasks(self) -> None:
        dialog = AddTasksDialog(self.default_directory, self)
        if dialog.exec() != AddTasksDialog.DialogCode.Accepted:
            return
        existing = {(task.directory.casefold(), task.filename.casefold()) for task in self.tasks}
        added, duplicates = 0, []
        for task in dialog.tasks:
            key = (task.directory.casefold(), task.filename.casefold())
            if key in existing:
                duplicates.append(task.filename)
                continue
            existing.add(key)
            if Path(task.target_path).exists():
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
        resumed = False
        for task in self._selected_tasks():
            if task.status in {"paused", "failed", "cancelled"}:
                task.status, task.error = "queued", ""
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
                task.status, task.speed = "cancelled", 0
                self.repository.save(task)
        self._refresh_table()

    def _retry_failed(self) -> None:
        retried = False
        for task in self.tasks:
            if task.status == "failed":
                task.status, task.error = "queued", ""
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
            QMessageBox.warning(self, "无法移除", "请先取消或暂停正在运行的任务，再移除它们。")
            return
        answer = QMessageBox.question(
            self, "确认移除",
            f"确定从任务列表移除 {len(selected)} 个任务吗？\n不会删除已下载文件或 .part 临时文件。"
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
            task.status, task.error = "downloading", ""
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
        if status in {"downloading", "retrying"}:
            task.status = status
            if status == "retrying":
                task.error = detail
        self.repository.save(task)
        self._refresh_table()

    def _on_completed(self, task_id: str, status: str, error: str) -> None:
        task = self._find_task(task_id)
        if task:
            task.status, task.speed, task.error = status, 0.0, error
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

    def _refresh_table(self, *_args) -> None:
        selected_ids = {task.id for task in self._selected_tasks()}
        completed = failed = active = total_known = downloaded_known = 0
        active_speed = 0.0

        for task in self.tasks:
            completed += task.status == "completed"
            failed += task.status == "failed"
            active += task.status in {"downloading", "retrying"}
            if task.total:
                total_known += task.total
                downloaded_known += min(task.downloaded, task.total)
            if task.status in {"downloading", "retrying"}:
                active_speed += task.speed

        status = self.status_filter.currentData()
        visible_tasks = filter_tasks(self.tasks, self.search_edit.text(), status)
        self.table.setRowCount(len(visible_tasks))
        for row, task in enumerate(visible_tasks):
            values = [
                task.filename, self._status_label(task.status), "",
                self._size(task.downloaded), self._size(task.total),
                f"{self._size(int(task.speed))}/s" if task.speed > 0 else "—",
                self._eta(task), task.directory,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in {1, 3, 4, 5, 6}:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if column == 0:
                    item.setToolTip(task.error or task.url)
                    item.setData(Qt.ItemDataRole.UserRole, task.id)
                elif column == 7:
                    item.setToolTip(task.directory)
                self.table.setItem(row, column, item)

            progress = QProgressBar()
            progress.setTextVisible(False)
            progress.setRange(0, 100)
            progress.setValue(int(task.progress or 0))
            progress.setFixedWidth(112)
            self.table.setCellWidget(row, 2, progress)
            if task.id in selected_ids:
                self.table.selectRow(row)

        self.table.setVisible(bool(visible_tasks))
        self.empty_state.setVisible(not visible_tasks)
        if not self.tasks:
            self.empty_state.setText("还没有下载任务\n点击「添加下载」导入 curl 命令")
        else:
            self.empty_state.setText("没有找到匹配的任务\n试试其他关键词或状态筛选")
        self.filter_count.setText(f"显示 {len(visible_tasks)} / {len(self.tasks)} 项")
        self.metric_total.setText(str(len(self.tasks)))
        self.metric_active.setText(str(active))
        self.metric_completed.setText(str(completed))
        self.metric_failed.setText(str(failed))
        self.queue_summary.setText("队列运行中" if self.queue_enabled else "队列待命")
        if total_known:
            self.overall.setValue(int(min(100, downloaded_known * 100 / total_known)))
        else:
            self.overall.setValue(100 if self.tasks and completed == len(self.tasks) else 0)
        self.summary.setText(
            f"共 {len(self.tasks)} 项  ·  已完成 {completed} 项  ·  "
            f"活动速度 {self._size(int(active_speed))}/s"
        )
        self.engine_pill.setText("●  下载引擎运行中" if self.workers else "●  下载引擎待命")

    @staticmethod
    def _status_label(status: str) -> str:
        return {
            "queued": "等待中", "downloading": "下载中", "retrying": "重试中",
            "paused": "已暂停", "cancelled": "已取消", "completed": "已完成",
            "failed": "下载失败",
        }.get(status, status)

    def closeEvent(self, event) -> None:
        self.scheduler.stop()
        self.queue_enabled = False
        active = list(self.workers.values())
        for worker in active:
            worker.request_pause()
        for worker in active:
            worker.wait()
        for task in self.tasks:
            if task.status in {"downloading", "retrying", "queued"}:
                task.status, task.speed = "paused", 0
            self.repository.save(task)
        event.accept()
