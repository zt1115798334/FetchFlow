from __future__ import annotations

"""FetchFlow 0.2.0 visual system.

The palette borrows the calm, cockpit-like hierarchy of modern automotive
infotainment interfaces: graphite surfaces, restrained orange accents,
high-contrast typography and generous spacing.
"""

APP_QSS = r"""
* { font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 13px; }
QMainWindow, QDialog { background: #101216; color: #F3F4F6; }
QWidget { color: #F3F4F6; }
QLabel { background: transparent; }
QFrame#Sidebar { background: #171A20; border: 1px solid #252932; border-radius: 20px; }
QFrame#Panel, QFrame#MetricCard { background: #191D24; border: 1px solid #292E38; border-radius: 18px; }
QFrame#MetricCard[accent="true"] { background: #211D1A; border: 1px solid #493326; }
QLabel#Brand { color: #FFFFFF; font-size: 22px; font-weight: 800; letter-spacing: 1px; }
QLabel#BrandMark { background: #FF6A2A; color: #101216; border-radius: 10px; font-size: 17px; font-weight: 900; min-width: 38px; max-width: 38px; min-height: 38px; max-height: 38px; }
QLabel#Eyebrow { color: #8D95A3; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; }
QLabel#PageTitle { color: #FFFFFF; font-size: 27px; font-weight: 800; }
QLabel#PageSubtitle { color: #929AA8; font-size: 12px; }
QLabel#MetricValue { color: #FFFFFF; font-size: 27px; font-weight: 800; }
QLabel#MetricHint { color: #697382; font-size: 10px; }
QLabel#SectionTitle { color: #F4F5F7; font-size: 15px; font-weight: 700; }
QLabel#SectionHint { color: #818A98; font-size: 11px; }
QLabel#Pill { background: #252B34; color: #B8C0CC; border-radius: 10px; padding: 5px 10px; font-size: 10px; font-weight: 700; }
QPushButton { background: #252A33; color: #E8EBF0; border: 1px solid #343B47; border-radius: 10px; padding: 9px 15px; min-height: 18px; font-weight: 600; }
QPushButton:hover { background: #303743; border-color: #505A69; }
QPushButton:pressed { background: #20242B; }
QPushButton:disabled { color: #5D6571; background: #1B1F26; border-color: #282D36; }
QPushButton#PrimaryButton { background: #FF6A2A; color: #17120F; border: 1px solid #FF6A2A; font-weight: 800; }
QPushButton#PrimaryButton:hover { background: #FF7B42; border-color: #FF7B42; }
QPushButton#QuietButton { background: transparent; border-color: #343B47; }
QPushButton#DangerButton { color: #FF9B91; border-color: #5B3435; background: #2A2023; }
QPushButton#SidebarItem { text-align: left; padding: 12px 14px; background: transparent; border: 1px solid transparent; color: #A5ADBA; border-radius: 11px; }
QPushButton#SidebarItem:checked { color: #FFFFFF; background: #292D35; border-color: #393F49; }
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox { background: #11151B; color: #F2F4F7; border: 1px solid #343B47; border-radius: 10px; padding: 10px; selection-background-color: #FF6A2A; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #FF814D; }
QComboBox QAbstractItemView { background: #191D24; color: #F2F4F7; selection-background-color: #34302D; border: 1px solid #343B47; }\nQTableWidget { background: #191D24; alternate-background-color: #1D222A; color: #E8EBF0; border: none; gridline-color: #292F39; selection-background-color: #34302D; selection-color: #FFFFFF; outline: 0; }
QHeaderView::section { background: #20252D; color: #929BA9; border: none; border-bottom: 1px solid #303743; padding: 12px 8px; font-size: 10px; font-weight: 700; }
QTableWidget::item { padding: 8px 5px; border-bottom: 1px solid #272D36; }
QProgressBar { background: #303640; color: #FFFFFF; border: none; border-radius: 5px; text-align: center; min-height: 8px; max-height: 8px; }
QProgressBar::chunk { background: #FF6A2A; border-radius: 5px; }
QScrollBar:vertical { background: transparent; width: 9px; margin: 2px; }
QScrollBar::handle:vertical { background: #424A57; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QStatusBar { color: #7F8998; background: #101216; border-top: 1px solid #252A33; }
QMessageBox { background: #191D24; }
QDialogButtonBox QPushButton { min-width: 90px; }
"""
