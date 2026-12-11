from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication

from fetchflow import __version__
from fetchflow.core.database import TaskRepository
from fetchflow.ui.main_window import MainWindow
from fetchflow.ui.theme import APP_QSS


def main() -> None:
    QApplication.setOrganizationName("FetchFlow")
    QApplication.setApplicationName("FetchFlow")

    app = QApplication(sys.argv)
    app.setApplicationDisplayName(f"FetchFlow {__version__}")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_QSS)

    data_root = Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
    )
    data_root.mkdir(parents=True, exist_ok=True)

    downloads_root = Path.home() / "Downloads" / "FetchFlow"
    downloads_root.mkdir(parents=True, exist_ok=True)

    repository = TaskRepository(data_root / "fetchflow.db")
    window = MainWindow(repository, str(downloads_root))
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
