import logging
import time
from concurrent.futures import ThreadPoolExecutor, Future
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from zipscan.archive_parser import ArchiveParser, ParseResult, detect_archive_format
from zipscan.database import Database
from zipscan.models import ArchiveRecord, EntryRecord
from zipscan.paths import DB_PATH

logger = logging.getLogger("zipscan.gui.worker")

SUPPORTED_SUFFIXES = {".zip", ".rar", ".7z"}


class ScanWorkerSignals(QObject):
    discovery_started = Signal()
    file_discovered = Signal(str)
    discovery_finished = Signal(int)
    archive_started = Signal(str)
    archive_finished = Signal(str, int)
    archive_failed = Signal(str, str)
    progress_updated = Signal(int, int, int, int)
    status_message = Signal(str)
    scan_finished = Signal()
    scan_cancelled = Signal()
    scan_error = Signal(str)


class ScanWorker(QThread):
    def __init__(
        self,
        root_dirs: list[str],
        root_files: list[str],
        unrar_path: str = "",
        max_workers: int = 4,
        parent=None,
    ):
        super().__init__(parent)
        self.signals = ScanWorkerSignals()
        self.root_dirs = root_dirs
        self.root_files = root_files
        self.unrar_path = unrar_path
        self.max_workers = max(max_workers, 1)
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def _is_cancelled(self) -> bool:
        return self._cancelled

    def run(self) -> None:
        try:
            self._run_scan()
        except Exception as exc:
            logger.exception("scan worker error")
            self.signals.scan_error.emit(str(exc))

    def _run_scan(self) -> None:
        self.signals.status_message.emit("正在查找压缩包...")
        self.signals.discovery_started.emit()

        archives = self._collect_archives()
        if self._is_cancelled():
            self.signals.scan_cancelled.emit()
            return

        self.signals.discovery_finished.emit(len(archives))
        if not archives:
            self.signals.status_message.emit("未找到压缩包")
            self.signals.scan_finished.emit()
            return

        self.signals.status_message.emit(f"发现 {len(archives)} 个压缩包，开始扫描...")

        db = Database(DB_PATH)
        try:
            self._parse_and_write(archives, db)
        finally:
            db.close()

        if self._is_cancelled():
            self.signals.scan_cancelled.emit()
        else:
            self.signals.scan_finished.emit()

    def _collect_archives(self) -> list[Path]:
        found: set[Path] = set()
        for file_path in self.root_files:
            path = Path(file_path)
            if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
                found.add(path.resolve())
                self.signals.file_discovered.emit(str(path))
            if self._is_cancelled():
                return []

        for dir_path in self.root_dirs:
            root = Path(dir_path)
            if not root.exists():
                logger.warning("scan root does not exist: %s", root)
                continue
            for path in root.rglob("*"):
                if self._is_cancelled():
                    return []
                if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
                    resolved = path.resolve()
                    if resolved not in found:
                        found.add(resolved)
                        self.signals.file_discovered.emit(str(path))
        return sorted(found)

    def _parse_and_write(self, archives: list[Path], db: Database) -> None:
        total = len(archives)
        success = 0
        failed = 0
        done = 0

        parser = ArchiveParser(unrar_path=self.unrar_path)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures: list[Future[ParseResult]] = [
                executor.submit(self._parse_one, parser, archive_path)
                for archive_path in archives
            ]

            for archive_path, future in zip(archives, futures):
                if self._is_cancelled():
                    for f in futures:
                        f.cancel()
                    break

                self.signals.archive_started.emit(str(archive_path))
                try:
                    result = future.result()
                except Exception as exc:
                    logger.exception("parse future failed")
                    result = self._failed_result(archive_path, str(exc))

                db.replace_archive(result.archive, result.entries)
                done += 1
                if result.archive.scan_status == "success":
                    success += 1
                    self.signals.archive_finished.emit(
                        str(archive_path), result.archive.entry_count
                    )
                else:
                    failed += 1
                    self.signals.archive_failed.emit(
                        str(archive_path), result.archive.error_message
                    )

                self.signals.progress_updated.emit(done, total, success, failed)
                self.signals.status_message.emit(
                    f"扫描中 {done}/{total} ({100 * done // total}%)  成功 {success}  失败 {failed}  当前：{archive_path.name}"
                )

    def _parse_one(self, parser: ArchiveParser, archive_path: Path) -> ParseResult:
        return parser.parse(archive_path)

    def _failed_result(self, archive_path: Path, message: str) -> ParseResult:
        return ParseResult(
            ArchiveRecord(
                file_path=str(archive_path),
                file_name=archive_path.name,
                file_size=archive_path.stat().st_size if archive_path.exists() else 0,
                modified_time=int(archive_path.stat().st_mtime) if archive_path.exists() else 0,
                format=detect_archive_format(archive_path),
                entry_count=0,
                total_uncompressed_size=0,
                scan_status="failed",
                error_message=message,
                scanned_at=int(time.time()),
            ),
            entries=[],
        )


class SearchWorkerSignals(QObject):
    search_finished = Signal(object)
    search_error = Signal(str)


class SearchWorker(QThread):
    def __init__(self, keyword: str, limit: int = 200, parent=None):
        super().__init__(parent)
        self.keyword = keyword
        self.limit = limit
        self.signals = SearchWorkerSignals()

    def run(self) -> None:
        try:
            from zipscan.search import SearchService

            db = Database(DB_PATH)
            try:
                service = SearchService(db)
                result = service.search(self.keyword, limit=self.limit)
                self.signals.search_finished.emit(result)
            finally:
                db.close()
        except Exception as exc:
            logger.exception("search worker error")
            self.signals.search_error.emit(str(exc))


class ReportWorkerSignals(QObject):
    report_finished = Signal(str)
    report_error = Signal(str)


class ReportWorker(QThread):
    def __init__(
        self,
        mode: str,
        archive_path: str = "",
        keyword: str = "",
        parent=None,
    ):
        super().__init__(parent)
        self.mode = mode
        self.archive_path = archive_path
        self.keyword = keyword
        self.signals = ReportWorkerSignals()

    def run(self) -> None:
        try:
            db = Database(DB_PATH)
            try:
                from zipscan.report import ReportPreviewer

                previewer = ReportPreviewer(db)
                if self.mode == "archive":
                    path = previewer.preview_archive(self.archive_path)
                elif self.mode == "search":
                    path = previewer.preview_search(self.keyword)
                else:
                    path = previewer.preview_search("")
                self.signals.report_finished.emit(str(path))
            finally:
                db.close()
        except Exception as exc:
            logger.exception("report worker error")
            self.signals.report_error.emit(str(exc))
