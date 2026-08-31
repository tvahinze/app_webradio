import json
import os
import sys

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import (
    QAction,
    QApplication,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QToolBar,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from player import PlayerError, RadioPlayer
from radio_api import RadioBrowserClient, RadioBrowserError
from station_store import (
    STATION_FIELDS,
    TYPE_FOLDER,
    TYPE_STATION,
    default_tree,
    new_folder,
    new_station,
    normalize_tree,
    station_from_api,
    stream_url,
)
from vscode_theme import apply_vscode_theme

APP_NAME = "WebRadio"
ICON_NAME = "icon_webradio.png"


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    bases = []
    if getattr(sys, "frozen", False):
        bases.append(getattr(sys, "_MEIPASS", app_dir()))
    bases.append(app_dir())
    for base in bases:
        candidate = os.path.join(base, name)
        if os.path.exists(candidate):
            return candidate
    return os.path.join(app_dir(), name)


DATA_FILE = os.path.join(app_dir(), "stations.json")
ICON_FILE = resource_path(ICON_NAME)


def section_header(text):
    label = QLabel(text)
    label.setObjectName("sectionHeader")
    return label


def tab_label(text):
    label = QLabel(text)
    label.setObjectName("tabLabel")
    return label


class SearchWorker(QtCore.QThread):
    finished_ok = QtCore.pyqtSignal(list, str)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, client, params, parent=None):
        super().__init__(parent)
        self.client = client
        self.params = params

    def run(self):
        try:
            results = self.client.search_stations(**self.params) or []
            if not isinstance(results, list):
                raise RadioBrowserError("Unerwartete API-Antwort")
            self.finished_ok.emit(results, self.client.active_server)
        except Exception as exc:
            self.failed.emit(str(exc))


class ClickWorker(QtCore.QThread):
    finished_ok = QtCore.pyqtSignal(dict)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, client, stationuuid, parent=None):
        super().__init__(parent)
        self.client = client
        self.stationuuid = stationuuid

    def run(self):
        try:
            payload = self.client.click_station(self.stationuuid) or {}
            self.finished_ok.emit(payload if isinstance(payload, dict) else {})
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 760)
        if os.path.exists(ICON_FILE):
            self.setWindowIcon(QtGui.QIcon(ICON_FILE))

        self.api = RadioBrowserClient()
        self.player = RadioPlayer()
        self.search_worker = None
        self.click_worker = None
        self.search_results = []
        self.playing_station = None

        self._build_menu()
        self._build_toolbar()
        self._build_central()
        self._build_statusbar()

        self.meta_timer = QtCore.QTimer(self)
        self.meta_timer.setInterval(4000)
        self.meta_timer.timeout.connect(self.refresh_now_playing)
        self.meta_timer.start()

        self.load_tree_from_file()
        self.set_play_state(False, "Bereit")

    def _build_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Datei")
        load_action = QAction("Laden", self)
        load_action.setShortcut("Ctrl+O")
        load_action.triggered.connect(self.load_tree_from_file)
        file_menu.addAction(load_action)
        save_action = QAction("Alle speichern", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_tree_to_file)
        file_menu.addAction(save_action)
        file_menu.addSeparator()
        exit_action = QAction("Beenden", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        play_menu = menubar.addMenu("Wiedergabe")
        self.play_action = QAction("Play", self)
        self.play_action.setShortcut("F5")
        self.play_action.triggered.connect(self.toggle_play)
        play_menu.addAction(self.play_action)
        stop_action = QAction("Stop", self)
        stop_action.triggered.connect(self.stop_playback)
        play_menu.addAction(stop_action)

        search_menu = menubar.addMenu("Suche")
        search_action = QAction("Sender suchen", self)
        search_action.setShortcut("Ctrl+F")
        search_action.triggered.connect(self.run_search)
        search_menu.addAction(search_action)

    def _build_toolbar(self):
        toolbar = QToolBar("Aktionen")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setIconSize(QtCore.QSize(16, 16))
        self.addToolBar(toolbar)

        def add_btn(text, slot, tooltip=None):
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tooltip or text)
            btn.clicked.connect(slot)
            toolbar.addWidget(btn)
            return btn

        self.tb_play = add_btn("Play", self.toggle_play, "Wiedergabe starten / stoppen (F5)")
        add_btn("Stop", self.stop_playback)
        add_btn("Node speichern", self.save_node)
        add_btn("Alle speichern", self.save_tree_to_file, "Senderbaum speichern (Ctrl+S)")
        add_btn("Ordner", self.add_folder_root)
        add_btn("Suchen", self.run_search, "Radio-Browser durchsuchen (Ctrl+F)")

    def _build_central(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        activity = QFrame()
        activity.setObjectName("activityBar")
        activity.setFixedWidth(48)
        act_layout = QVBoxLayout(activity)
        act_layout.setContentsMargins(0, 12, 0, 12)
        act_layout.setSpacing(8)

        def activity_btn(text, tooltip):
            btn = QToolButton()
            btn.setObjectName("activityButton")
            btn.setText(text)
            btn.setToolTip(tooltip)
            btn.setCheckable(True)
            btn.setChecked(True)
            btn.setFixedSize(36, 36)
            btn.setAutoRaise(True)
            return btn

        self.activity_explorer_btn = activity_btn("☰", "Explorer ein-/ausblenden")
        self.activity_search_btn = activity_btn("⌕", "Suche ein-/ausblenden")
        self.activity_explorer_btn.clicked.connect(self.toggle_explorer_panel)
        self.activity_search_btn.clicked.connect(self.toggle_search_panel)
        act_layout.addWidget(self.activity_explorer_btn, 0, QtCore.Qt.AlignHCenter)
        act_layout.addWidget(self.activity_search_btn, 0, QtCore.Qt.AlignHCenter)
        act_layout.addStretch()
        root.addWidget(activity)

        splitter = QSplitter(QtCore.Qt.Horizontal)
        splitter.setHandleWidth(1)
        root.addWidget(splitter)
        self.main_splitter = splitter
        self._explorer_width = 280
        self._search_width = 420

        sidebar = QFrame()
        sidebar.setObjectName("sideBar")
        sidebar.setMinimumWidth(180)
        self.sidebar = sidebar
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(0)
        side_layout.addWidget(section_header("EXPLORER"))

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setAnimated(True)
        self.tree.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.on_tree_context)
        self.tree.itemClicked.connect(self.on_item_selected)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        side_layout.addWidget(self.tree, 3)

        side_layout.addWidget(section_header("SENDER"))
        form_wrap = QWidget()
        form_layout = QVBoxLayout(form_wrap)
        form_layout.setContentsMargins(12, 4, 12, 12)
        form = QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignLeft)
        form.setFormAlignment(QtCore.Qt.AlignTop)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(8)
        self.station_name = QLineEdit()
        self.station_url = QLineEdit()
        self.station_homepage = QLineEdit()
        self.station_country = QLineEdit()
        self.station_language = QLineEdit()
        self.station_tags = QLineEdit()
        self.station_codec = QLineEdit()
        self.station_bitrate = QLineEdit()
        self.station_uuid = QLineEdit()
        self.station_uuid.setReadOnly(True)
        form.addRow("Name", self.station_name)
        form.addRow("Stream-URL", self.station_url)
        form.addRow("Homepage", self.station_homepage)
        form.addRow("Land", self.station_country)
        form.addRow("Sprache", self.station_language)
        form.addRow("Tags", self.station_tags)
        form.addRow("Codec", self.station_codec)
        form.addRow("Bitrate", self.station_bitrate)
        form.addRow("UUID", self.station_uuid)
        form_layout.addLayout(form)

        btn_row = QHBoxLayout()
        self.save_btn = QPushButton("Node speichern")
        self.save_btn.clicked.connect(self.save_node)
        self.play_btn = QPushButton("Play")
        self.play_btn.clicked.connect(self.toggle_play)
        self.add_folder_btn = QPushButton("Ordner")
        self.add_folder_btn.setObjectName("secondaryButton")
        self.add_folder_btn.clicked.connect(self.add_folder_root)
        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.play_btn)
        btn_row.addWidget(self.add_folder_btn)
        form_layout.addLayout(btn_row)
        side_layout.addWidget(form_wrap, 2)
        splitter.addWidget(sidebar)

        editor_split = QSplitter(QtCore.Qt.Vertical)
        editor_split.setHandleWidth(1)

        player_pane = QFrame()
        player_pane.setObjectName("editorPane")
        player_layout = QVBoxLayout(player_pane)
        player_layout.setContentsMargins(0, 0, 0, 0)
        player_layout.setSpacing(0)
        player_layout.addWidget(tab_label("NOW PLAYING"))

        player_body = QWidget()
        player_body_layout = QVBoxLayout(player_body)
        player_body_layout.setContentsMargins(24, 18, 24, 18)
        player_body_layout.setSpacing(10)
        self.now_title = QLabel("Kein Sender")
        self.now_title.setObjectName("nowPlayingTitle")
        self.now_title.setWordWrap(True)
        self.now_meta = QLabel("Wähle einen Sender im Explorer oder in der Suche.")
        self.now_meta.setObjectName("nowPlayingMeta")
        self.now_meta.setWordWrap(True)
        self.now_stream = QLabel("")
        self.now_stream.setWordWrap(True)
        player_body_layout.addWidget(self.now_title)
        player_body_layout.addWidget(self.now_meta)
        player_body_layout.addWidget(self.now_stream)

        controls = QHBoxLayout()
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("secondaryButton")
        self.stop_btn.clicked.connect(self.stop_playback)
        self.volume = QSlider(QtCore.Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(80)
        self.volume.setFixedWidth(160)
        self.volume.valueChanged.connect(self.on_volume_changed)
        self.volume_label = QLabel("80%")
        self.play_btn_main = QPushButton("Play")
        self.play_btn_main.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_btn_main)
        controls.addWidget(self.stop_btn)
        controls.addSpacing(12)
        controls.addWidget(QLabel("Lautstärke"))
        controls.addWidget(self.volume)
        controls.addWidget(self.volume_label)
        controls.addStretch()
        player_body_layout.addLayout(controls)
        player_body_layout.addStretch()
        player_layout.addWidget(player_body, 1)
        editor_split.addWidget(player_pane)

        log_panel = QFrame()
        log_panel.setObjectName("panelPane")
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(0)
        log_layout.addWidget(section_header("AUSGABE"))
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Status, Suche und Wiedergabe")
        log_layout.addWidget(self.log)
        editor_split.addWidget(log_panel)
        editor_split.setStretchFactor(0, 3)
        editor_split.setStretchFactor(1, 1)
        editor_split.setSizes([420, 180])
        splitter.addWidget(editor_split)

        search_panel = QFrame()
        search_panel.setObjectName("sideBar")
        search_panel.setMinimumWidth(220)
        self.search_panel = search_panel
        search_layout = QVBoxLayout(search_panel)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(0)
        search_layout.addWidget(section_header("SUCHE"))

        search_body = QWidget()
        search_body_layout = QVBoxLayout(search_body)
        search_body_layout.setContentsMargins(12, 8, 12, 12)
        search_body_layout.setSpacing(8)
        search_form = QFormLayout()
        search_form.setHorizontalSpacing(8)
        search_form.setVerticalSpacing(6)
        self.search_name = QLineEdit()
        self.search_name.setPlaceholderText("z. B. SWR3")
        self.search_name.returnPressed.connect(self.run_search)
        self.search_country = QLineEdit()
        self.search_country.setPlaceholderText("DE oder Germany")
        self.search_tag = QLineEdit()
        self.search_tag.setPlaceholderText("pop, news, jazz")
        self.search_language = QLineEdit()
        self.search_language.setPlaceholderText("german")
        self.search_limit = QSpinBox()
        self.search_limit.setRange(1, 200)
        self.search_limit.setValue(40)
        search_form.addRow("Name", self.search_name)
        search_form.addRow("Land", self.search_country)
        search_form.addRow("Tag", self.search_tag)
        search_form.addRow("Sprache", self.search_language)
        search_form.addRow("Limit", self.search_limit)
        search_body_layout.addLayout(search_form)

        search_btns = QHBoxLayout()
        self.search_btn = QPushButton("Suchen")
        self.search_btn.clicked.connect(self.run_search)
        self.add_result_btn = QPushButton("Zum Baum")
        self.add_result_btn.setObjectName("secondaryButton")
        self.add_result_btn.clicked.connect(self.add_selected_result)
        search_btns.addWidget(self.search_btn)
        search_btns.addWidget(self.add_result_btn)
        search_body_layout.addLayout(search_btns)

        self.result_table = QTableWidget(0, 5)
        self.result_table.setHorizontalHeaderLabels(["Name", "Land", "Codec", "Bitrate", "Tags"])
        self.result_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.result_table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.result_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.setShowGrid(False)
        header = self.result_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        self.result_table.itemSelectionChanged.connect(self.on_result_selected)
        self.result_table.itemDoubleClicked.connect(self.play_selected_result)
        search_body_layout.addWidget(self.result_table, 1)
        search_layout.addWidget(search_body, 1)
        splitter.addWidget(search_panel)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([280, 580, 420])
        splitter.splitterMoved.connect(self._remember_splitter_sizes)

    def _remember_splitter_sizes(self, *_args):
        sizes = self.main_splitter.sizes()
        if len(sizes) != 3:
            return
        if sizes[0] > 0:
            self._explorer_width = sizes[0]
        if sizes[2] > 0:
            self._search_width = sizes[2]

    def toggle_explorer_panel(self, checked=None):
        if checked is None:
            checked = self.activity_explorer_btn.isChecked()
        sizes = self.main_splitter.sizes()
        if len(sizes) != 3:
            return
        if checked:
            width = self._explorer_width or 280
            self.sidebar.show()
            self.main_splitter.setSizes([width, max(sizes[1], 1), sizes[2]])
        else:
            if sizes[0] > 0:
                self._explorer_width = sizes[0]
            self.sidebar.hide()
            self.main_splitter.setSizes([0, sizes[0] + sizes[1], sizes[2]])
        self.activity_explorer_btn.setChecked(checked)

    def toggle_search_panel(self, checked=None):
        if checked is None:
            checked = self.activity_search_btn.isChecked()
        sizes = self.main_splitter.sizes()
        if len(sizes) != 3:
            return
        if checked:
            width = self._search_width or 420
            self.search_panel.show()
            self.main_splitter.setSizes([sizes[0], max(sizes[1], 1), width])
        else:
            if sizes[2] > 0:
                self._search_width = sizes[2]
            self.search_panel.hide()
            self.main_splitter.setSizes([sizes[0], sizes[1] + sizes[2], 0])
        self.activity_search_btn.setChecked(checked)

    def _build_statusbar(self):
        bar = QStatusBar()
        bar.setSizeGripEnabled(False)
        self.setStatusBar(bar)
        self.status_play = QLabel("Gestoppt")
        self.status_server = QLabel("kein Server")
        self.status_station = QLabel("kein Sender")
        self.status_msg = QLabel("Bereit")
        bar.addWidget(self.status_play)
        bar.addWidget(self.status_server)
        bar.addWidget(self.status_station)
        bar.addPermanentWidget(self.status_msg)

    def set_play_state(self, playing, message=""):
        if playing:
            self.statusBar().setStyleSheet("QStatusBar { background-color: #007acc; color: #ffffff; }")
            self.status_play.setText("● Spielt")
            self.play_btn.setText("Stop")
            self.play_btn_main.setText("Stop")
            self.tb_play.setText("Stop")
            self.play_action.setText("Stop")
        else:
            self.statusBar().setStyleSheet("QStatusBar { background-color: #3c3c3c; color: #ffffff; }")
            self.status_play.setText("○ Gestoppt")
            self.play_btn.setText("Play")
            self.play_btn_main.setText("Play")
            self.tb_play.setText("Play")
            self.play_action.setText("Play")
        if message:
            self.status_msg.setText(message)

    def append_log(self, text):
        self.log.append(text)
        self.status_msg.setText(text)

    def load_tree_from_file(self):
        self.tree.clear()
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for node in normalize_tree(data):
                    self._load_node(self.tree.invisibleRootItem(), node)
                self.append_log("Senderbaum geladen.")
            except Exception as exc:
                QMessageBox.warning(self, "Fehler", f"Laden fehlgeschlagen: {exc}")
        else:
            for node in default_tree():
                self._load_node(self.tree.invisibleRootItem(), node)
            self.append_log("Neuer Senderbaum angelegt.")

    def _load_node(self, parent_item, node_data):
        item = QTreeWidgetItem(parent_item, [node_data.get("name", "unnamed")])
        item.setData(0, QtCore.Qt.UserRole, node_data)
        if node_data.get("type") == TYPE_FOLDER:
            for child in node_data.get("children", []):
                self._load_node(item, child)

    def save_tree_to_file(self):
        data = []
        root = self.tree.invisibleRootItem()
        for i in range(root.childCount()):
            data.append(self._serialize_node(root.child(i)))
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.append_log("Gespeichert")
        except Exception as exc:
            QMessageBox.warning(self, "Fehler", f"Speichern fehlgeschlagen: {exc}")

    def _serialize_node(self, item):
        nd = item.data(0, QtCore.Qt.UserRole) or {}
        result = {"name": item.text(0), "type": nd.get("type", TYPE_FOLDER)}
        if result["type"] == TYPE_FOLDER:
            result["children"] = [
                self._serialize_node(item.child(i)) for i in range(item.childCount())
            ]
        else:
            result.update(new_station(item.text(0), **{k: nd.get(k) for k in STATION_FIELDS}))
            result["name"] = item.text(0)
        return result

    def on_tree_context(self, pos):
        item = self.tree.itemAt(pos)
        menu = QtWidgets.QMenu()
        add_folder = menu.addAction("Ordner hinzufügen")
        add_station = menu.addAction("Sender hinzufügen")
        play_action = menu.addAction("Play")
        delete = menu.addAction("Löschen")
        play_action.setEnabled(bool(item and (item.data(0, QtCore.Qt.UserRole) or {}).get("type") == TYPE_STATION))
        action = menu.exec_(self.tree.mapToGlobal(pos))
        if action == add_folder:
            if item is None:
                self.add_folder_root()
            else:
                self.add_folder(item)
        elif action == add_station:
            parent = item if item is not None else self.tree.invisibleRootItem()
            self.add_station(parent)
        elif action == play_action and item is not None:
            self.play_tree_item(item)
        elif action == delete and item is not None:
            parent = item.parent() or self.tree.invisibleRootItem()
            parent.removeChild(item)

    def add_folder_root(self):
        name, ok = QInputDialog.getText(self, "Ordnername", "Name des Ordners:")
        if ok and name:
            item = QTreeWidgetItem(self.tree, [name])
            item.setData(0, QtCore.Qt.UserRole, new_folder(name))

    def add_folder(self, parent_item):
        nd = parent_item.data(0, QtCore.Qt.UserRole) or {}
        if nd.get("type") == TYPE_STATION:
            parent_item = parent_item.parent() or self.tree.invisibleRootItem()
        name, ok = QInputDialog.getText(self, "Ordnername", "Name des Ordners:")
        if ok and name:
            item = QTreeWidgetItem(parent_item, [name])
            item.setData(0, QtCore.Qt.UserRole, new_folder(name))
            if isinstance(parent_item, QTreeWidgetItem):
                parent_item.setExpanded(True)

    def add_station(self, parent_item):
        if isinstance(parent_item, QTreeWidgetItem):
            nd = parent_item.data(0, QtCore.Qt.UserRole) or {}
            if nd.get("type") == TYPE_STATION:
                parent_item = parent_item.parent() or self.tree.invisibleRootItem()
        name, ok = QInputDialog.getText(self, "Sendername", "Name des Senders:")
        if ok and name:
            item = QTreeWidgetItem(parent_item, [name])
            item.setData(0, QtCore.Qt.UserRole, new_station(name))
            if isinstance(parent_item, QTreeWidgetItem):
                parent_item.setExpanded(True)
            self.tree.setCurrentItem(item)
            self.on_item_selected(item, 0)

    def on_item_selected(self, item, _col):
        nd = item.data(0, QtCore.Qt.UserRole) or {}
        if nd.get("type") == TYPE_STATION:
            self.station_name.setText(item.text(0))
            self.station_url.setText(stream_url(nd))
            self.station_homepage.setText(str(nd.get("homepage", "")))
            self.station_country.setText(str(nd.get("country") or nd.get("countrycode") or ""))
            self.station_language.setText(str(nd.get("language", "")))
            self.station_tags.setText(str(nd.get("tags", "")))
            self.station_codec.setText(str(nd.get("codec", "")))
            self.station_bitrate.setText(str(nd.get("bitrate") or ""))
            self.station_uuid.setText(str(nd.get("stationuuid", "")))
        else:
            self.station_name.setText(item.text(0))
            self.station_url.clear()
            self.station_homepage.clear()
            self.station_country.clear()
            self.station_language.clear()
            self.station_tags.clear()
            self.station_codec.clear()
            self.station_bitrate.clear()
            self.station_uuid.clear()

    def on_item_double_clicked(self, item, _col):
        self.play_tree_item(item)

    def save_node(self):
        item = self.tree.currentItem()
        if not item:
            QMessageBox.information(self, "Info", "Bitte zuerst einen Knoten auswählen.")
            return
        nd = item.data(0, QtCore.Qt.UserRole) or {}
        name = self.station_name.text().strip() or item.text(0)
        item.setText(0, name)
        if nd.get("type") != TYPE_STATION:
            nd = {"name": name, "type": TYPE_FOLDER, "children": nd.get("children", [])}
            item.setData(0, QtCore.Qt.UserRole, nd)
            self.append_log("Ordner gespeichert")
            return
        bitrate_text = self.station_bitrate.text().strip()
        try:
            bitrate = int(bitrate_text) if bitrate_text else 0
        except ValueError:
            bitrate = 0
        updated = new_station(
            name,
            stationuuid=self.station_uuid.text().strip(),
            url=self.station_url.text().strip(),
            url_resolved=self.station_url.text().strip(),
            homepage=self.station_homepage.text().strip(),
            country=self.station_country.text().strip(),
            language=self.station_language.text().strip(),
            tags=self.station_tags.text().strip(),
            codec=self.station_codec.text().strip(),
            bitrate=bitrate,
            favicon=nd.get("favicon", ""),
            countrycode=nd.get("countrycode", ""),
            state=nd.get("state", ""),
        )
        item.setData(0, QtCore.Qt.UserRole, updated)
        self.append_log("Knoten gespeichert")

    def current_station_data(self):
        item = self.tree.currentItem()
        if item is None:
            return None
        nd = item.data(0, QtCore.Qt.UserRole) or {}
        if nd.get("type") != TYPE_STATION:
            return None
        return nd, item

    def toggle_play(self):
        if self.player.is_playing() or self.playing_station:
            self.stop_playback()
            return
        current = self.current_station_data()
        if current:
            self.play_tree_item(current[1])
            return
        if self.result_table.currentRow() >= 0:
            self.play_selected_result()
            return
        QMessageBox.information(self, "Info", "Bitte einen Sender im Baum oder in der Suche auswählen.")

    def play_tree_item(self, item):
        nd = item.data(0, QtCore.Qt.UserRole) or {}
        if nd.get("type") != TYPE_STATION:
            return
        self.save_node()
        nd = item.data(0, QtCore.Qt.UserRole) or {}
        self.start_playback(nd)

    def start_playback(self, station):
        url = stream_url(station)
        if not url:
            QMessageBox.information(self, "Info", "Für diesen Sender ist keine Stream-URL hinterlegt.")
            return
        try:
            self.player.play(url)
        except PlayerError as exc:
            self.set_play_state(False, "Fehler")
            QMessageBox.warning(self, "Player-Fehler", str(exc))
            return
        self.playing_station = station
        self.now_title.setText(station.get("name") or "Unbekannt")
        bits = []
        if station.get("country") or station.get("countrycode"):
            bits.append(str(station.get("country") or station.get("countrycode")))
        if station.get("codec"):
            bits.append(str(station.get("codec")))
        if station.get("bitrate"):
            bits.append(f"{station.get('bitrate')} kbps")
        if station.get("tags"):
            bits.append(str(station.get("tags")))
        self.now_meta.setText("  ·  ".join(bits) or "Webradio")
        self.now_stream.setText(url)
        self.status_station.setText(station.get("name") or "Sender")
        self.set_play_state(True, f"Spielt: {station.get('name')}")
        self.append_log(f"Play: {station.get('name')} ({url})")
        uuid = station.get("stationuuid")
        if uuid:
            self.click_worker = ClickWorker(self.api, uuid, self)
            self.click_worker.finished_ok.connect(self.on_click_ok)
            self.click_worker.failed.connect(lambda msg: self.append_log(f"Click-Count: {msg}"))
            self.click_worker.start()

    def stop_playback(self):
        try:
            self.player.stop()
        except Exception as exc:
            QMessageBox.warning(self, "Fehler", str(exc))
            return
        self.playing_station = None
        self.now_title.setText("Kein Sender")
        self.now_meta.setText("Wiedergabe gestoppt.")
        self.now_stream.setText("")
        self.status_station.setText("kein Sender")
        self.set_play_state(False, "Gestoppt")
        self.append_log("Stop")

    def on_volume_changed(self, value):
        volume = self.player.set_volume(value)
        self.volume_label.setText(f"{volume}%")

    def refresh_now_playing(self):
        if not self.playing_station:
            return
        playing = self.player.is_playing()
        meta = self.player.now_playing()
        if meta:
            self.now_meta.setText(meta)
        if playing:
            self.set_play_state(True)
        elif self.playing_station:
            self.status_play.setText("● Verbinde")

    def run_search(self):
        if self.search_worker and self.search_worker.isRunning():
            return
        params = {
            "name": self.search_name.text().strip(),
            "country": self.search_country.text().strip(),
            "tag": self.search_tag.text().strip(),
            "language": self.search_language.text().strip(),
            "limit": self.search_limit.value(),
        }
        self.search_btn.setEnabled(False)
        self.append_log("Suche läuft ...")
        self.search_worker = SearchWorker(self.api, params, self)
        self.search_worker.finished_ok.connect(self.on_search_ok)
        self.search_worker.failed.connect(self.on_search_failed)
        self.search_worker.finished.connect(lambda: self.search_btn.setEnabled(True))
        self.search_worker.start()

    def on_search_ok(self, results, server):
        self.search_results = results
        self.status_server.setText(server or "radio-browser")
        self.result_table.setRowCount(0)
        for record in results:
            row = self.result_table.rowCount()
            self.result_table.insertRow(row)
            values = [
                str(record.get("name") or ""),
                str(record.get("countrycode") or record.get("country") or ""),
                str(record.get("codec") or ""),
                str(record.get("bitrate") or ""),
                str(record.get("tags") or ""),
            ]
            for col, value in enumerate(values):
                self.result_table.setItem(row, col, QTableWidgetItem(value))
        self.append_log(f"{len(results)} Sender gefunden ({server})")

    def on_search_failed(self, message):
        self.append_log(f"Suche fehlgeschlagen: {message}")
        QMessageBox.warning(self, "Radio-Browser", message)

    def on_result_selected(self):
        record = self.selected_result()
        if not record:
            return
        self.now_title.setText(str(record.get("name") or "Unbekannt"))
        self.now_meta.setText(
            "  ·  ".join(
                part
                for part in [
                    str(record.get("country") or record.get("countrycode") or ""),
                    str(record.get("codec") or ""),
                    f"{record.get('bitrate')} kbps" if record.get("bitrate") else "",
                    str(record.get("tags") or ""),
                ]
                if part
            )
            or "Suchergebnis"
        )
        self.now_stream.setText(str(record.get("url_resolved") or record.get("url") or ""))

    def selected_result(self):
        row = self.result_table.currentRow()
        if row < 0 or row >= len(self.search_results):
            return None
        return self.search_results[row]

    def play_selected_result(self, *_args):
        record = self.selected_result()
        if not record:
            return
        self.start_playback(station_from_api(record))

    def add_selected_result(self):
        record = self.selected_result()
        if not record:
            QMessageBox.information(self, "Info", "Bitte zuerst ein Suchergebnis auswählen.")
            return
        parent = self.tree.currentItem() or self.tree.invisibleRootItem()
        if isinstance(parent, QTreeWidgetItem):
            nd = parent.data(0, QtCore.Qt.UserRole) or {}
            if nd.get("type") == TYPE_STATION:
                parent = parent.parent() or self.tree.invisibleRootItem()
        station = station_from_api(record)
        item = QTreeWidgetItem(parent, [station["name"]])
        item.setData(0, QtCore.Qt.UserRole, station)
        if isinstance(parent, QTreeWidgetItem):
            parent.setExpanded(True)
        self.tree.setCurrentItem(item)
        self.on_item_selected(item, 0)
        self.append_log(f"Zum Baum: {station['name']}")

    def on_click_ok(self, payload):
        url = str(payload.get("url") or "").strip()
        if url and self.playing_station:
            self.append_log("Stream-URL von Radio-Browser übernommen.")
            if url != stream_url(self.playing_station):
                try:
                    self.player.play(url)
                    self.now_stream.setText(url)
                except PlayerError as exc:
                    self.append_log(str(exc))

    def closeEvent(self, event):
        self.stop_playback()
        event.accept()


def main():
    app = QApplication(sys.argv)
    apply_vscode_theme(app)
    if os.path.exists(ICON_FILE):
        app.setWindowIcon(QtGui.QIcon(ICON_FILE))
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
