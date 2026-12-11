from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTextEdit, QVBoxLayout,
)

from fetchflow.core.curl_parser import parse_curl_text


class AddTasksDialog(QDialog):
    def __init__(self, default_directory: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加下载任务")
        self.resize(760, 520)
        self.tasks = []

        root = QVBoxLayout(self)
        root.addWidget(QLabel("粘贴 curl / curl.exe 命令（支持多条命令，每条以 curl 开头）："))

        self.command_edit = QTextEdit()
        self.command_edit.setPlaceholderText(
            'curl.exe -L -C - "https://example.com/file.zip" -o "file.zip" -A "FetchFlow"\n'
            'curl.exe "https://example.com/image.jpg" -o "image.jpg"\n\n'
            "也可以从文本文件复制多条命令。程序不会执行 shell 命令，只解析支持的参数。"
        )
        root.addWidget(self.command_edit, 1)

        root.addWidget(QLabel("下载目录："))
        directory_row = QHBoxLayout()
        self.directory_edit = QLineEdit(str(Path(default_directory).expanduser()))
        browse = QPushButton("浏览…")
        browse.clicked.connect(self._browse)
        directory_row.addWidget(self.directory_edit, 1)
        directory_row.addWidget(browse)
        root.addLayout(directory_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("解析并添加")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self._parse)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _browse(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, "选择下载目录", self.directory_edit.text()
        )
        if directory:
            self.directory_edit.setText(directory)

    def _parse(self) -> None:
        directory = self.directory_edit.text().strip()
        if not directory:
            QMessageBox.warning(self, "缺少目录", "请先选择下载目录。")
            return

        raw = self.command_edit.toPlainText()
        try:
            tasks = parse_curl_text(raw, directory)
        except ValueError as exc:
            QMessageBox.warning(self, "解析失败", str(exc))
            return

        if not tasks:
            QMessageBox.information(self, "没有任务", "没有识别到有效的 curl 命令。")
            return

        self.tasks = tasks
        self.accept()
