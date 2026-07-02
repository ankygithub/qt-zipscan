from dataclasses import dataclass
from pathlib import Path

from .archive_parser import ArchiveParser, ParseResult, detect_archive_format
from .database import Database


SUPPORTED_SUFFIXES = {".zip", ".rar", ".7z"}


@dataclass(frozen=True)
class ScanDirResult:
    total_archives: int
    success_count: int
    failed_count: int


class ScannerService:
    def __init__(self, db: Database, unrar_path: str = ""):
        self.db = db
        self.parser = ArchiveParser(unrar_path=unrar_path)

    def scan_file(self, path: str | Path) -> ParseResult:
        archive_path = Path(path)
        result = self.parser.parse(archive_path)
        self.db.replace_archive(result.archive, result.entries)
        return result

    def scan_dir(self, root: str | Path) -> ScanDirResult:
        root_path = Path(root)
        archives = [path for path in root_path.rglob("*") if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES]
        success = 0
        failed = 0
        for archive in archives:
            result = self.scan_file(archive)
            if result.archive.scan_status == "success":
                success += 1
            else:
                failed += 1
        return ScanDirResult(len(archives), success, failed)
