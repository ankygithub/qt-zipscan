import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableView,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from zipscan.config import AppConfig, load_or_create_config, save_config
from zipscan.database import Database
from zipscan.dependencies import find_existing_unrar_path
from zipscan.formatter import format_size
from zipscan.models import SearchResult
from zipscan.paths import CONFIG_PATH, DB_PATH

from .archive_tree import populate_archive_tree
from .icons import create_app_icon
from .scan_worker import ReportWorker, ScanWorker, SearchWorker
from .table_models import SimpleTableModel

logger = logging.getLogger("zipscan.gui.main")

CONTENT_HEADERS = ["类型", "名称", "内部路径", "大小", "修改时间"]
SEARCH_HEADERS = ["类型", "名称", "内部路径", "所属压缩包", "压缩包路径", "大小", "修改时间"]
PREVIEW_LIMIT = 200


def _format_time(ts: int) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Qt-ZipScan 压缩包索引工具")
        self.setWindowIcon(create_app_icon())
        self.resize(1400, 900)
        self.setMinimumSize(1000, 600)

        self.config = self._load_config()
        self.unrar_path = self.config.tools.get("unrar_path", "")
        self.table_preview_limit = self.config.ui.get("table_preview_limit", PREVIEW_LIMIT)
        self.max_workers = self.config.scanner.get("max_workers", 4)

        self._pending_dirs: list[str] = []
        self._pending_files: list[str] = []
        self._scan_worker: ScanWorker | None = None
        self._search_worker: SearchWorker | None = None
        self._report_worker: ReportWorker | None = None
        self._selected_archive_path: str = ""

        self._build_ui()
        self._apply_light_theme()
        self._refresh_tree()
        self._refresh_stats()

    def _load_config(self) -> AppConfig:
        config = load_or_create_config(CONFIG_PATH)
        detected = find_existing_unrar_path(config.tools.get("unrar_path", ""))
        if detected:
            if str(detected) != config.tools.get("unrar_path"):
                config = AppConfig(
                    tools={**config.tools, "unrar_path": str(detected)},
                    ui=config.ui,
                    scanner=config.scanner,
                )
                save_config(config, CONFIG_PATH)
        return config

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 16, 16, 12)
        layout.setSpacing(12)

        self._build_top_bar(layout)
        self._build_workspace(layout)
        self._build_status_bar(layout)

    def _build_top_bar(self, layout: QVBoxLayout) -> None:
        top = QWidget()
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(10)

        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText("请选择目录或添加压缩文件")
        self.source_input.setReadOnly(True)

        self.choose_dir_btn = QPushButton("选择目录")
        self.choose_dir_btn.setToolTip("递归扫描目录下的 ZIP / RAR / 7Z")
        self.choose_dir_btn.clicked.connect(self._on_choose_dir)

        self.add_file_btn = QPushButton("添加文件")
        self.add_file_btn.setToolTip("多选压缩文件加入扫描队列")
        self.add_file_btn.clicked.connect(self._on_add_files)

        self.start_scan_btn = QPushButton("开始扫描")
        self.start_scan_btn.setToolTip("开始后台扫描")
        self.start_scan_btn.clicked.connect(self._on_start_scan)

        self.cancel_scan_btn = QPushButton("取消扫描")
        self.cancel_scan_btn.setToolTip("取消当前扫描任务")
        self.cancel_scan_btn.setEnabled(False)
        self.cancel_scan_btn.clicked.connect(self._on_cancel_scan)

        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)

        self.current_file_label = QLabel("当前处理：等待扫描")
        self.current_file_label.setStyleSheet("color: #5a6b7c;")

        top_layout.addWidget(QLabel("扫描来源"))
        top_layout.addWidget(self.source_input, 3)
        top_layout.addWidget(self.choose_dir_btn)
        top_layout.addWidget(self.add_file_btn)
        top_layout.addWidget(self.start_scan_btn)
        top_layout.addWidget(self.cancel_scan_btn)

        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(4)
        progress_layout.addWidget(self.current_file_label)
        progress_layout.addWidget(self.progress_bar)

        top_layout.addLayout(progress_layout, 4)
        layout.addWidget(top)

    def _build_workspace(self, layout: QVBoxLayout) -> None:
        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)

        left_header = QLabel("已扫描目录 / 压缩包库")
        left_header.setStyleSheet("font-weight: bold; color: #17202c;")
        left_layout.addWidget(left_header)

        self.tree_filter = QLineEdit()
        self.tree_filter.setPlaceholderText("筛选压缩包...")
        self.tree_filter.textChanged.connect(self._on_tree_filter_changed)
        left_layout.addWidget(self.tree_filter)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_tree_context_menu)
        self.tree.currentItemChanged.connect(self._on_tree_selection_changed)
        left_layout.addWidget(self.tree)

        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        search_line = QWidget()
        search_layout = QHBoxLayout(search_line)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入压缩包名、内部文件名或目录名...")
        self.search_input.returnPressed.connect(self._on_search)

        search_btn = QPushButton("搜索")
        search_btn.clicked.connect(self._on_search)

        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self._on_clear_search)

        preview_btn = QPushButton("预览报告")
        preview_btn.setToolTip("生成临时 HTML 报告并用浏览器打开")
        preview_btn.clicked.connect(self._on_preview_report)

        search_layout.addWidget(QLabel("搜索"))
        search_layout.addWidget(self.search_input, 3)
        search_layout.addWidget(search_btn)
        search_layout.addWidget(clear_btn)
        search_layout.addStretch()
        search_layout.addWidget(preview_btn)
        right_layout.addWidget(search_line)

        self.tabs = QTabWidget()
        self.tabs.currentChanged.connect(self._on_tab_changed)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)

        self.content_title = QLabel("未选择压缩包")
        self.content_title.setStyleSheet("font-weight: bold; color: #17202c; font-size: 14px;")
        self.content_hint = QLabel("点击左侧压缩包查看内容")
        self.content_hint.setStyleSheet("color: #5a6b7c;")
        self.content_overflow = QLabel("")
        self.content_overflow.setStyleSheet("color: #8da3b8; padding-top: 6px;")

        self.content_table = QTableView()
        self.content_model = SimpleTableModel(CONTENT_HEADERS)
        self.content_table.setModel(self.content_model)
        self.content_table.horizontalHeader().setStretchLastSection(True)
        self.content_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.content_table.setAlternatingRowColors(True)

        content_layout.addWidget(self.content_title)
        content_layout.addWidget(self.content_hint)
        content_layout.addWidget(self.content_table)
        content_layout.addWidget(self.content_overflow)

        search_widget = QWidget()
        search_layout = QVBoxLayout(search_widget)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(8)

        self.search_title = QLabel("搜索结果")
        self.search_title.setStyleSheet("font-weight: bold; color: #17202c; font-size: 14px;")
        self.search_hint = QLabel("输入关键字后搜索")
        self.search_hint.setStyleSheet("color: #5a6b7c;")
        self.search_overflow = QLabel("")
        self.search_overflow.setStyleSheet("color: #8da3b8; padding-top: 6px;")

        self.search_table = QTableView()
        self.search_model = SimpleTableModel(SEARCH_HEADERS)
        self.search_table.setModel(self.search_model)
        self.search_table.horizontalHeader().setStretchLastSection(True)
        self.search_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.search_table.setAlternatingRowColors(True)

        search_layout.addWidget(self.search_title)
        search_layout.addWidget(self.search_hint)
        search_layout.addWidget(self.search_table)
        search_layout.addWidget(self.search_overflow)

        self.tabs.addTab(content_widget, "压缩包内容")
        self.tabs.addTab(search_widget, "搜索结果")
        right_layout.addWidget(self.tabs)

        splitter.addWidget(right)
        splitter.setSizes([360, 940])
        layout.addWidget(splitter, 1)

    def _build_status_bar(self, layout: QVBoxLayout) -> None:
        status = QWidget()
        status_layout = QHBoxLayout(status)
        status_layout.setContentsMargins(8, 6, 8, 6)
        status_layout.setSpacing(20)

        self.archive_stat = QLabel("已扫描压缩包：0")
        self.entry_stat = QLabel("内部条目：0")
        self.fail_stat = QLabel("失败：0")
        self.db_path_label = QLabel(f"数据库：{DB_PATH}")
        self.status_message = QLabel("就绪")

        status_layout.addWidget(self.status_message)
        status_layout.addStretch()
        status_layout.addWidget(self.archive_stat)
        status_layout.addWidget(self.entry_stat)
        status_layout.addWidget(self.fail_stat)
        status_layout.addWidget(self.db_path_label)

        frame = QFrame()
        frame.setLayout(status_layout)
        frame.setStyleSheet("background: #eef3f9; border-top: 1px solid #d9e2ee; border-radius: 4px;")
        layout.addWidget(frame)

    def _apply_light_theme(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background: #f4f7fb;
            }
            QWidget {
                font-family: "Microsoft YaHei", "PingFang SC", Arial, sans-serif;
                font-size: 13px;
                color: #17202c;
            }
            QLineEdit {
                background: #ffffff;
                border: 1px solid #d9e2ee;
                border-radius: 6px;
                padding: 6px 10px;
            }
            QLineEdit:focus {
                border: 1px solid #4a90e2;
            }
            QPushButton {
                background: #ffffff;
                border: 1px solid #d9e2ee;
                border-radius: 6px;
                padding: 6px 14px;
                color: #17202c;
            }
            QPushButton:hover {
                background: #eef3f9;
            }
            QPushButton:disabled {
                color: #a8b6c8;
                background: #f4f7fb;
            }
            QPushButton#primary {
                background: #4a90e2;
                color: white;
                border: none;
            }
            QPushButton#primary:hover {
                background: #357abd;
            }
            QPushButton#primary:disabled {
                background: #a8c8ec;
            }
            QProgressBar {
                border: 1px solid #d9e2ee;
                border-radius: 4px;
                background: #ffffff;
                text-align: center;
            }
            QProgressBar::chunk {
                background: #4a90e2;
                border-radius: 4px;
            }
            QTreeWidget {
                background: #ffffff;
                border: 1px solid #d9e2ee;
                border-radius: 6px;
                padding: 6px;
            }
            QTreeWidget::item {
                padding: 4px 2px;
            }
            QTableView {
                background: #ffffff;
                border: 1px solid #d9e2ee;
                border-radius: 6px;
                gridline-color: #e7edf5;
            }
            QHeaderView::section {
                background: #eef3f9;
                padding: 6px;
                border: 1px solid #d9e2ee;
                font-weight: bold;
            }
            QTabWidget::pane {
                border: 1px solid #d9e2ee;
                border-radius: 6px;
                background: #ffffff;
            }
            QTabBar::tab {
                background: #eef3f9;
                border: 1px solid #d9e2ee;
                padding: 8px 16px;
                margin-right: 4px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                border-bottom: 1px solid #ffffff;
            }
            """
        )
        self.start_scan_btn.setObjectName("primary")

    def _on_choose_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择扫描目录")
        if path:
            self._pending_dirs = [path]
            self._pending_files = []
            self.source_input.setText(path)
            logger.info("directory selected: %s", path)

    def _on_add_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "添加压缩文件",
            "",
            "压缩文件 (*.zip *.rar *.7z);;所有文件 (*.*)",
        )
        if files:
            self._pending_files = files
            if self._pending_dirs:
                self.source_input.setText(f"已添加 {len(files)} 个文件，同时保留目录 {self._pending_dirs[0]}")
            else:
                self.source_input.setText(f"已添加 {len(files)} 个文件到扫描队列")
            logger.info("files added: %d", len(files))

    def _on_start_scan(self) -> None:
        if not self._pending_dirs and not self._pending_files:
            QMessageBox.information(self, "提示", "请先选择目录或添加压缩文件")
            return

        if self._scan_worker is not None and self._scan_worker.isRunning():
            QMessageBox.information(self, "提示", "扫描任务正在进行中")
            return

        self._set_scanning_ui(True)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setValue(0)
        self.current_file_label.setText("正在查找压缩包...")

        self._scan_worker = ScanWorker(
            root_dirs=self._pending_dirs[:],
            root_files=self._pending_files[:],
            unrar_path=self.unrar_path,
            max_workers=self.max_workers,
            parent=self,
        )
        self._scan_worker.signals.discovery_started.connect(self._on_discovery_started)
        self._scan_worker.signals.discovery_finished.connect(self._on_discovery_finished)
        self._scan_worker.signals.progress_updated.connect(self._on_progress_updated)
        self._scan_worker.signals.status_message.connect(self._on_status_message)
        self._scan_worker.signals.scan_finished.connect(self._on_scan_finished)
        self._scan_worker.signals.scan_cancelled.connect(self._on_scan_cancelled)
        self._scan_worker.signals.scan_error.connect(self._on_scan_error)
        self._scan_worker.signals.archive_failed.connect(self._on_archive_failed)
        self._scan_worker.start()
        logger.info("scan started: dirs=%s files=%s", self._pending_dirs, self._pending_files)

    def _on_cancel_scan(self) -> None:
        if self._scan_worker is not None:
            self._scan_worker.cancel()
            self.status_message.setText("正在取消扫描...")
            logger.info("scan cancellation requested")

    def _on_discovery_started(self) -> None:
        self.progress_bar.setRange(0, 0)
        self.current_file_label.setText("正在递归查找压缩包...")

    def _on_discovery_finished(self, total: int) -> None:
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(0)
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)

    def _on_progress_updated(self, done: int, total: int, success: int, failed: int) -> None:
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(done)

    def _on_status_message(self, message: str) -> None:
        self.status_message.setText(message)
        self.current_file_label.setText(message)

    def _on_scan_finished(self) -> None:
        self._set_scanning_ui(False)
        self.status_message.setText("扫描完成")
        self.current_file_label.setText("扫描完成")
        self._refresh_tree()
        self._refresh_stats()
        self._run_search("")
        logger.info("scan finished")

    def _on_scan_cancelled(self) -> None:
        self._set_scanning_ui(False)
        self.status_message.setText("扫描已取消，已入库数据保留")
        self.current_file_label.setText("已取消")
        self._refresh_tree()
        self._refresh_stats()
        logger.info("scan cancelled")

    def _on_scan_error(self, message: str) -> None:
        self._set_scanning_ui(False)
        self.status_message.setText(f"扫描出错：{message}")
        QMessageBox.critical(self, "扫描错误", message)
        logger.error("scan error: %s", message)

    def _on_archive_failed(self, file_path: str, error: str) -> None:
        logger.warning("archive failed: %s error=%s", file_path, error)

    def _set_scanning_ui(self, scanning: bool) -> None:
        self.start_scan_btn.setEnabled(not scanning)
        self.cancel_scan_btn.setEnabled(scanning)
        self.choose_dir_btn.setEnabled(not scanning)
        self.add_file_btn.setEnabled(not scanning)

    def _on_tree_selection_changed(self, current, previous) -> None:
        if current is None:
            return
        archive_path = current.data(0, Qt.UserRole)
        if not archive_path:
            return
        self._selected_archive_path = archive_path
        self.tabs.setCurrentIndex(0)
        self._load_archive_content(archive_path)

    def _on_tree_context_menu(self, pos) -> None:
        item = self.tree.itemAt(pos)
        if item is None:
            return
        archive_path = item.data(0, Qt.UserRole)
        is_archive = bool(archive_path)

        menu = QMenu(self)
        if is_archive:
            delete_action = menu.addAction("删除该压缩包扫描记录")
            delete_action.triggered.connect(lambda: self._delete_archive_by_path(archive_path))
        else:
            prefix = self._tree_item_path_prefix(item)
            if prefix:
                delete_action = menu.addAction(f"删除该目录下所有扫描记录")
                delete_action.triggered.connect(lambda: self._delete_archives_under_prefix(prefix))
            else:
                return
        menu.exec(self.tree.mapToGlobal(pos))

    def _tree_item_path_prefix(self, item: QTreeWidgetItem) -> str:
        # 从顶层向下拼接路径，盘符节点特殊处理
        parts = []
        current = item
        while current is not None:
            text = current.text(0)
            parts.append(text)
            current = current.parent()
        if not parts:
            return ""
        parts.reverse()
        # 顶层盘符节点，parts[0] 形如 "[东芝14T] J:"
        drive_text = parts[0]
        if "] " in drive_text:
            drive = drive_text.split("] ", 1)[1]
        else:
            drive = drive_text
        if len(parts) == 1:
            return drive + "\\"
        return drive + "\\" + "\\".join(parts[1:])

    def _delete_archive_by_path(self, archive_path: str) -> None:
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除该压缩包的扫描记录吗？\n{archive_path}",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        db = Database(DB_PATH)
        try:
            db.conn.execute("DELETE FROM archives WHERE file_path=?", (archive_path,))
            db.conn.commit()
            logger.info("deleted archive record: %s", archive_path)
        finally:
            db.close()
        self._refresh_tree()
        self._refresh_stats()
        self._run_search("")
        self.status_message.setText("已删除扫描记录")

    def _delete_archives_under_prefix(self, prefix: str) -> None:
        prefix_path = Path(prefix)
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除该目录下所有压缩包的扫描记录吗？\n{prefix_path}",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        db = Database(DB_PATH)
        try:
            db.conn.execute(
                "DELETE FROM archives WHERE file_path LIKE ?",
                (str(prefix_path) + "%",),
            )
            db.conn.commit()
            logger.info("deleted archive records under: %s", prefix_path)
        finally:
            db.close()
        self._refresh_tree()
        self._refresh_stats()
        self._run_search("")
        self.status_message.setText("已删除目录下扫描记录")

    def _load_archive_content(self, archive_path: str) -> None:
        db = Database(DB_PATH)
        try:
            archive_id = db.archive_id_by_path(archive_path)
            if archive_id is None:
                self.content_title.setText(archive_path)
                self.content_hint.setText("该压缩包尚未入库或扫描失败")
                self.content_model.set_rows([])
                self.content_overflow.setText("")
                return

            total, entries = db.get_archive_preview(archive_path, limit=self.table_preview_limit)
            rows = []
            for e in entries:
                rows.append([
                    "目录" if e.is_directory else "文件",
                    e.entry_name,
                    e.entry_path,
                    "" if e.is_directory else format_size(e.size),
                    _format_time(e.modified_time),
                ])
            self.content_model.set_rows(rows)
            archive_row = db.conn.execute(
                "SELECT file_size, modified_time FROM archives WHERE id=?", (archive_id,)
            ).fetchone()
            size_text = format_size(archive_row[0] or 0) if archive_row else ""
            self.content_title.setText(f"{archive_path}  （{size_text}）")
            self.content_hint.setText(f"内部条目：共 {total} 条，界面显示前 {len(rows)} 条")
            if total > len(rows):
                self.content_overflow.setText(
                    f"还有 {total - len(rows)} 条未在界面显示。点击“预览报告”查看完整内容。"
                )
            else:
                self.content_overflow.setText("")
        finally:
            db.close()

    def _on_search(self) -> None:
        keyword = self.search_input.text().strip()
        self._run_search(keyword)
        self.tabs.setCurrentIndex(1)

    def _run_search(self, keyword: str) -> None:
        self.search_title.setText(f"搜索：{keyword}" if keyword else "全部记录")
        self.search_hint.setText("正在查询数据库...")
        if self._search_worker is not None and self._search_worker.isRunning():
            self._search_worker.wait(1000)

        self._search_worker = SearchWorker(keyword, limit=self.table_preview_limit, parent=self)
        self._search_worker.signals.search_finished.connect(self._on_search_finished)
        self._search_worker.signals.search_error.connect(self._on_search_error)
        self._search_worker.start()

    def _on_search_finished(self, result: SearchResult) -> None:
        rows = []
        for r in result.rows:
            rows.append([
                r.match_type,
                r.name,
                r.entry_path,
                r.archive_name,
                r.archive_path,
                format_size(r.size),
                _format_time(r.modified_time),
            ])
        self.search_model.set_rows(rows)
        self.search_hint.setText(f"共命中 {result.total_count} 条，界面显示前 {len(rows)} 条")
        if result.total_count > len(rows):
            self.search_overflow.setText(
                f"还有 {result.total_count - len(rows)} 条未在界面显示。点击“预览报告”查看完整搜索结果。"
            )
        else:
            self.search_overflow.setText("")

    def _on_search_error(self, message: str) -> None:
        self.search_hint.setText(f"搜索出错：{message}")
        logger.error("search error: %s", message)

    def _on_clear_search(self) -> None:
        self.search_input.clear()
        self._run_search("")
        self.tabs.setCurrentIndex(1)

    def _on_preview_report(self) -> None:
        current_tab = self.tabs.currentIndex()
        if current_tab == 0 and self._selected_archive_path:
            mode = "archive"
            archive_path = self._selected_archive_path
            keyword = ""
        else:
            mode = "search"
            archive_path = ""
            keyword = self.search_input.text().strip()

        self.status_message.setText("正在生成预览报告...")
        self._report_worker = ReportWorker(
            mode=mode,
            archive_path=archive_path,
            keyword=keyword,
            parent=self,
        )
        self._report_worker.signals.report_finished.connect(self._on_report_finished)
        self._report_worker.signals.report_error.connect(self._on_report_error)
        self._report_worker.start()

    def _on_report_finished(self, path: str) -> None:
        self.status_message.setText(f"报告已生成：{path}")
        logger.info("report generated: %s", path)
        url = QUrl.fromLocalFile(path)
        QDesktopServices.openUrl(url)

    def _on_report_error(self, message: str) -> None:
        self.status_message.setText(f"生成报告失败：{message}")
        QMessageBox.critical(self, "报告错误", message)
        logger.error("report error: %s", message)

    def _on_tab_changed(self, index: int) -> None:
        if index == 0 and self._selected_archive_path:
            self._load_archive_content(self._selected_archive_path)

    def _on_tree_filter_changed(self, text: str) -> None:
        keyword = text.strip().lower()
        for i in range(self.tree.topLevelItemCount()):
            self._filter_tree_item(self.tree.topLevelItem(i), keyword)

    def _filter_tree_item(self, item, keyword: str) -> bool:
        text = item.text(0).lower()
        is_archive = bool(item.data(0, Qt.UserRole))
        child_visible = False
        for i in range(item.childCount()):
            if self._filter_tree_item(item.child(i), keyword):
                child_visible = True
        visible = child_visible or (is_archive and (not keyword or keyword in text))
        item.setHidden(not visible)
        return visible

    def _refresh_tree(self) -> None:
        db = Database(DB_PATH)
        try:
            rows = db.list_archives()
            populate_archive_tree(self.tree, rows)
            self._on_tree_filter_changed(self.tree_filter.text())
        finally:
            db.close()

    def _refresh_stats(self) -> None:
        db = Database(DB_PATH)
        try:
            stats = db.stats()
            self.archive_stat.setText(f"已扫描压缩包：{stats.archive_count}")
            self.entry_stat.setText(f"内部条目：{stats.entry_count}")
            self.fail_stat.setText(f"失败：{stats.failed_count}")
        finally:
            db.close()


def run_gui() -> int:
    # CLI 入口已经初始化过日志，这里复用已有配置
    logger.info("gui starting")

    try:
        # 让 Windows 任务栏使用当前应用图标而非 python.exe 图标
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("QtZipScan.App.0.1")
        except Exception:
            pass

        logger.info("creating QApplication")
        app = QApplication([])
        app.setFont(QFont("Microsoft YaHei", 10))
        app.setWindowIcon(create_app_icon())
        logger.info("creating MainWindow")
        window = MainWindow()
        logger.info("showing MainWindow")
        window.show()
        logger.info("entering event loop")
        return app.exec()
    except Exception:
        logger.exception("gui startup failed")
        raise
