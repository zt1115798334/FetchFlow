from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTextEdit, QVBoxLayout,
)

from fetchflow.core.curl_parser import parse_curl_text


class AddTasksDialog(QDialog):
    def __init__(self, default_directory: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加下载任务 · FetchFlow")
        self.resize(790, 610)
        self.setMinimumSize(650, 500)
        self.tasks = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(14)

        title = QLabel("添加下载任务")
        title.setStyleSheet("font-size:24px;font-weight:800;color:#FFFFFF;")
        subtitle = QLabel("粘贴 curl 命令，FetchFlow 会自动识别链接、请求头与文件名。")
        subtitle.setStyleSheet("color:#929AA8;font-size:12px;")
        root.addWidget(title)
        root.addWidget(subtitle)

        command_label = QLabel("CURL COMMANDS")
        command_label.setStyleSheet("color:#A2AAB7;font-size:10px;font-weight:800;letter-spacing:1.4px;")
        root.addWidget(command_label)

        self.command_edit = QTextEdit()
        self.command_edit.setAcceptRichText(False)
        self.command_edit.setPlaceholderText(
            'curl.exe -L -C - "https://example.com/file.zip" -o "file.zip" -A "FetchFlow"\n'
            'curl.exe "https://example.com/image.jpg" -o "image.jpg"\n\n'
            "支持一次粘贴多条命令。程序只解析支持的参数，不会执行 shell 命令。"
        )
        self.command_edit.setMinimumHeight(245)
        root.addWidget(self.command_edit, 1)

        directory_label = QLabel("SAVE LOCATION")
        directory_label.setStyleSheet("color:#A2AAB7;font-size:10px;font-weight:800;letter-spacing:1.4px;")
        root.addWidget(directory_label)
        directory_panel = QFrame()
        directory_panel.setObjectName("Panel")
        directory_row = QHBoxLayout(directory_panel)
        directory_row.setContentsMargins(12, 8, 10, 8)
        self.directory_edit = QLineEdit(str(Path(default_directory).expanduser()))
        self.directory_edit.setPlaceholderText("选择文件保存位置")
        browse = QPushButton("浏览文件夹")
        browse.setObjectName("QuietButton")
        browse.clicked.connect(self._browse)
        directory_row.addWidget(self.directory_edit, 1)
        directory_row.addWidget(browse)
        root.addWidget(directory_panel)

        note = QLabel("安全提示：粘贴的命令不会交给系统 Shell 执行；请确认 URL、Cookie 和 Authorization 等信息来源可信。")
        note.setWordWrap(True)
        note.setStyleSheet("color:#737D8B;font-size:11px;")
        root.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("解析并添加任务")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setObjectName("PrimaryButton")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("返回")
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
        try:
            tasks = parse_curl_text(self.command_edit.toPlainText(), directory)
        except ValueError as exc:
            QMessageBox.warning(self, "解析失败", str(exc))
            return
        if not tasks:
            QMessageBox.information(self, "没有任务", "没有识别到有效的 curl 命令。")
            return
        self.tasks = tasks
        self.accept()
