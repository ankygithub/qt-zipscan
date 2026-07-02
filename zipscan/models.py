from dataclasses import dataclass


@dataclass(frozen=True)
class ArchiveRecord:
    file_path: str
    file_name: str
    file_size: int
    modified_time: int
    format: str
    entry_count: int
    total_uncompressed_size: int
    scan_status: str
    error_message: str
    scanned_at: int


@dataclass(frozen=True)
class EntryRecord:
    entry_path: str
    entry_name: str
    is_directory: bool
    size: int
    modified_time: int


@dataclass(frozen=True)
class SearchRow:
    match_type: str
    name: str
    entry_path: str
    archive_name: str
    archive_path: str
    size: int
    modified_time: int


@dataclass(frozen=True)
class SearchResult:
    total_count: int
    rows: list["SearchRow"]


@dataclass(frozen=True)
class DatabaseStats:
    archive_count: int
    entry_count: int
    failed_count: int
