"""Visual Studio Code Dark+ Look-and-Feel für PyQt5."""

VSCODE_QSS = """
* {
    font-family: "Segoe UI", "Segoe UI Variable", sans-serif;
    font-size: 13px;
}

QMainWindow, QWidget {
    background-color: #1e1e1e;
    color: #cccccc;
}

QMenuBar {
    background-color: #3c3c3c;
    color: #cccccc;
    border: none;
    padding: 2px 4px;
}

QMenuBar::item {
    background: transparent;
    padding: 4px 10px;
}

QMenuBar::item:selected {
    background-color: #505050;
}

QMenu {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #454545;
    padding: 4px;
}

QMenu::item {
    padding: 5px 28px 5px 20px;
}

QMenu::item:selected {
    background-color: #094771;
    color: #ffffff;
}

QMenu::separator {
    height: 1px;
    background: #454545;
    margin: 4px 8px;
}

QToolBar {
    background-color: #3c3c3c;
    border: none;
    spacing: 4px;
    padding: 4px 8px;
}

QToolButton {
    background-color: transparent;
    color: #cccccc;
    border: 1px solid transparent;
    border-radius: 2px;
    padding: 4px 10px;
}

QToolButton:hover {
    background-color: #505050;
}

QToolButton:pressed, QToolButton:checked {
    background-color: #094771;
    color: #ffffff;
}

QSplitter::handle {
    background-color: #1e1e1e;
}

QSplitter::handle:horizontal {
    width: 1px;
    background-color: #474747;
}

QSplitter::handle:vertical {
    height: 1px;
    background-color: #474747;
}

QTreeWidget, QTreeView, QTableWidget, QListWidget {
    background-color: #252526;
    color: #cccccc;
    border: none;
    outline: none;
    show-decoration-selected: 1;
    alternate-background-color: #252526;
    gridline-color: #3c3c3c;
}

QTreeWidget::item, QTableWidget::item, QListWidget::item {
    height: 22px;
    padding-left: 2px;
}

QTreeWidget::item:hover, QTableWidget::item:hover, QListWidget::item:hover {
    background-color: #2a2d2e;
}

QTreeWidget::item:selected, QTableWidget::item:selected, QListWidget::item:selected {
    background-color: #094771;
    color: #ffffff;
}

QHeaderView::section {
    background-color: #252526;
    color: #bbbbbb;
    border: none;
    border-bottom: 1px solid #474747;
    padding: 6px 8px;
    font-weight: 600;
}

QLineEdit, QSpinBox, QComboBox {
    background-color: #3c3c3c;
    color: #cccccc;
    border: 1px solid #3c3c3c;
    border-radius: 2px;
    padding: 4px 8px;
    selection-background-color: #264f78;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1px solid #007acc;
}

QLineEdit:read-only {
    background-color: #2d2d2d;
}

QComboBox::drop-down {
    border: none;
    width: 18px;
}

QComboBox QAbstractItemView {
    background-color: #252526;
    color: #cccccc;
    selection-background-color: #094771;
    border: 1px solid #454545;
}

QSpinBox::up-button, QSpinBox::down-button {
    background: #3c3c3c;
    border: none;
    width: 16px;
}

QTextEdit {
    background-color: #1e1e1e;
    color: #d4d4d4;
    border: none;
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 12px;
    selection-background-color: #264f78;
}

QPushButton {
    background-color: #0e639c;
    color: #ffffff;
    border: none;
    border-radius: 2px;
    padding: 6px 14px;
}

QPushButton:hover {
    background-color: #1177bb;
}

QPushButton:pressed {
    background-color: #0d5a8f;
}

QPushButton:disabled {
    background-color: #3c3c3c;
    color: #777777;
}

QPushButton#secondaryButton {
    background-color: #3c3c3c;
    color: #cccccc;
}

QPushButton#secondaryButton:hover {
    background-color: #505050;
}

QPushButton#dangerButton {
    background-color: #5a1d1d;
    color: #f48771;
}

QPushButton#dangerButton:hover {
    background-color: #6e2424;
}

QCheckBox {
    color: #cccccc;
    spacing: 6px;
    background: transparent;
    padding-right: 4px;
}

QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #3c3c3c;
    border-radius: 2px;
    background-color: #3c3c3c;
}

QCheckBox::indicator:hover {
    border: 1px solid #007acc;
}

QCheckBox::indicator:checked {
    background-color: #007acc;
    border: 1px solid #007acc;
}

QSlider::groove:horizontal {
    height: 4px;
    background: #3c3c3c;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: #007acc;
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}

QSlider::sub-page:horizontal {
    background: #007acc;
    border-radius: 2px;
}

QLabel {
    color: #cccccc;
    background: transparent;
}

QLabel#sectionHeader {
    color: #bbbbbb;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    padding: 8px 12px 4px 12px;
    background-color: #252526;
}

QLabel#tabLabel {
    color: #ffffff;
    background-color: #1e1e1e;
    padding: 8px 16px;
    border-top: 2px solid #007acc;
}

QLabel#nowPlayingTitle {
    color: #ffffff;
    font-size: 18px;
    font-weight: 600;
    background: transparent;
}

QLabel#nowPlayingMeta {
    color: #9cdcfe;
    background: transparent;
}

QToolButton#activityButton {
    color: #858585;
    background: transparent;
    border: none;
    border-left: 2px solid transparent;
    border-radius: 0;
    font-size: 14px;
    font-weight: 600;
    padding: 0;
}

QToolButton#activityButton:hover {
    color: #ffffff;
    background-color: #2c2c2c;
}

QToolButton#activityButton:checked {
    color: #ffffff;
    border-left: 2px solid #ffffff;
    background: transparent;
}

QFrame#activityBar {
    background-color: #333333;
    border: none;
}

QFrame#sideBar, QFrame#editorPane, QFrame#panelPane {
    background-color: #252526;
    border: none;
}

QFrame#editorPane {
    background-color: #1e1e1e;
}

QStatusBar {
    background-color: #007acc;
    color: #ffffff;
    border: none;
    min-height: 22px;
    max-height: 22px;
}

QStatusBar QLabel {
    color: #ffffff;
    padding: 0 10px;
    background: transparent;
}

QScrollBar:vertical {
    background: #1e1e1e;
    width: 10px;
    margin: 0;
    border: none;
}

QScrollBar::handle:vertical {
    background: #424242;
    min-height: 24px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #4e4e4e;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    height: 0;
    background: none;
}

QScrollBar:horizontal {
    background: #1e1e1e;
    height: 10px;
    margin: 0;
    border: none;
}

QScrollBar::handle:horizontal {
    background: #424242;
    min-width: 24px;
    border-radius: 4px;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    width: 0;
    background: none;
}

QMessageBox {
    background-color: #252526;
}

QInputDialog {
    background-color: #252526;
}

QToolTip {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #454545;
    padding: 4px 8px;
}
"""


def apply_vscode_theme(app):
    app.setStyle("Fusion")
    app.setStyleSheet(VSCODE_QSS)
