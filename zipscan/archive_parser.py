import time
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from .models import ArchiveRecord, EntryRecord


@dataclass(frozen=True)
class ParseResult:
    archive: ArchiveRecord
    entries: list[EntryRecord]


def detect_archive_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".zip":
        return "ZIP"
    if suffix == ".rar":
        return "RAR"
    if suffix == ".7z":
        return "7Z"
    return "UNKNOWN"


def _timestamp(path: Path) -> int:
    return int(path.stat().st_mtime)


def _entry_name(entry_path: str) -> str:
    clean = entry_path.rstrip("/")
    if not clean:
        return entry_path
    return clean.split("/")[-1]


class ArchiveParser:
    def __init__(self, unrar_path: str = ""):
        self.unrar_path = unrar_path

    def parse(self, path: str | Path) -> ParseResult:
        archive_path = Path(path)
        fmt = detect_archive_format(archive_path)
        try:
            if fmt == "ZIP":
                entries = self._parse_zip(archive_path)
            elif fmt == "RAR":
                entries = self._parse_rar(archive_path)
            elif fmt == "7Z":
                entries = self._parse_7z(archive_path)
            else:
                raise ValueError(f"unsupported archive format: {archive_path.suffix}")
            total_size = sum(entry.size for entry in entries if not entry.is_directory)
            archive = ArchiveRecord(
                str(archive_path),
                archive_path.name,
                archive_path.stat().st_size,
                _timestamp(archive_path),
                fmt,
                len(entries),
                total_size,
                "success",
                "",
                int(time.time()),
            )
            return ParseResult(archive, entries)
        except Exception as exc:
            archive = ArchiveRecord(
                str(archive_path),
                archive_path.name,
                archive_path.stat().st_size if archive_path.exists() else 0,
                _timestamp(archive_path) if archive_path.exists() else 0,
                fmt,
                0,
                0,
                "failed",
                str(exc),
                int(time.time()),
            )
            return ParseResult(archive, [])

    def _parse_zip(self, path: Path) -> list[EntryRecord]:
        entries: list[EntryRecord] = []
        with ZipFile(path) as zf:
            for info in zf.infolist():
                entry_path = info.filename
                is_dir = info.is_dir()
                entries.append(EntryRecord(entry_path, _entry_name(entry_path), is_dir, 0 if is_dir else info.file_size, 0))
        return entries

    def _parse_rar(self, path: Path) -> list[EntryRecord]:
        import rarfile
        if self.unrar_path:
            rarfile.UNRAR_TOOL = self.unrar_path
        entries: list[EntryRecord] = []
        with rarfile.RarFile(path) as rf:
            for info in rf.infolist():
                entry_path = info.filename.replace("\\", "/")
                is_dir = info.isdir()
                entries.append(EntryRecord(entry_path, _entry_name(entry_path), is_dir, 0 if is_dir else info.file_size, 0))
        return entries

    def _parse_7z(self, path: Path) -> list[EntryRecord]:
        import py7zr
        entries: list[EntryRecord] = []
        with py7zr.SevenZipFile(path, mode="r") as zf:
            for info in zf.list():
                entry_path = info.filename.replace("\\", "/")
                is_dir = getattr(info, "is_directory", False)
                entries.append(EntryRecord(entry_path, _entry_name(entry_path), is_dir, 0 if is_dir else int(info.uncompressed or 0), 0))
        return entries
