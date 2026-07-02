# Qt-ZipScan Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a PySide6 Windows desktop tool and CLI that indexes ZIP/RAR/7Z archive contents into SQLite, supports database search, and generates temporary HTML preview reports.

**Architecture:** The project is split into focused modules: configuration and dependency detection, logging, database, archive parsers, scanner services, report generation, CLI, and GUI. GUI and CLI must call the same service layer so CLI tests validate the same behavior behind GUI buttons. Long-running scan/search/report work must run off the UI thread.

**Tech Stack:** Python 3.13, PySide6, SQLite, `zipfile`, `rarfile`, `py7zr`, `pytest`, static HTML/CSS/JS for preview reports.

---

## Source Documents

- Spec: `docs/superpowers/specs/2026-07-02-qt-zipscan-design.md`
- UI prototype: `ui-design/index.html`, `ui-design/styles.css`, `ui-design/app.js`
- User-provided large test archive: `J:\Downloads\笔趣阁全站网络小说合集 31w本\武侠修真.zip`

## Target File Structure

Create this structure:

```text
qt-zipscan/
├── main.py
├── requirements.txt
├── pytest.ini
├── .gitignore
├── zipscan/
│   ├── __init__.py
│   ├── archive_parser.py
│   ├── cli.py
│   ├── config.py
│   ├── database.py
│   ├── dependencies.py
│   ├── formatter.py
│   ├── logger.py
│   ├── models.py
│   ├── paths.py
│   ├── report.py
│   ├── scanner.py
│   └── search.py
├── gui/
│   ├── __init__.py
│   ├── archive_tree.py
│   ├── main_window.py
│   ├── scan_worker.py
│   └── table_models.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_archive_parser.py
│   ├── test_cli.py
│   ├── test_config.py
│   ├── test_database.py
│   ├── test_report.py
│   ├── test_scanner.py
│   └── test_search.py
└── tests/fixtures/
    ├── make_fixtures.py
    └── corrupt.zip
```

Responsibilities:

| File | Responsibility |
|---|---|
| `main.py` | Application entry point. Dispatches CLI commands and GUI startup. |
| `zipscan/paths.py` | Centralizes project/data/config/db/log paths. |
| `zipscan/logger.py` | Creates timestamped logs under `data/logs/` and refreshes `latest.log`. |
| `zipscan/config.py` | Loads, validates, auto-generates `data/config.json`. |
| `zipscan/dependencies.py` | Detects UnRAR path from config, PATH, registry, common paths. |
| `zipscan/models.py` | Dataclasses for archives, entries, scan sessions, search results, stats. |
| `zipscan/database.py` | SQLite schema, CRUD, search queries, replacement scan semantics. |
| `zipscan/archive_parser.py` | ZIP/RAR/7Z metadata parsing. Does not extract file contents. |
| `zipscan/scanner.py` | Directory/file scanning service and database writes. CLI uses this directly. |
| `zipscan/search.py` | Search service returning total count plus first 200 GUI rows. |
| `zipscan/report.py` | Temporary HTML report generation from complete database queries. |
| `zipscan/cli.py` | Implements `gui`, `scan-dir`, `scan-file`, `search`, `preview-search`, `preview-archive`, `stats`. |
| `gui/main_window.py` | PySide6 shell matching the approved prototype. |
| `gui/archive_tree.py` | Left tree grouped by real filesystem path. |
| `gui/table_models.py` | Two table models: archive content and search result previews. |
| `gui/scan_worker.py` | QThread workers for scan/search/report so UI never blocks. |

## Implementation Tasks

### Task 1: Project Scaffold and Runtime Paths

**Files:**
- Create: `requirements.txt`
- Create: `pytest.ini`
- Create: `.gitignore`
- Create: `main.py`
- Create: `zipscan/__init__.py`
- Create: `zipscan/paths.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Create dependency files**

Create `requirements.txt`:

```text
PySide6
rarfile
py7zr
pytest
```

Create `pytest.ini`:

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
```

Create `.gitignore`:

```gitignore
__pycache__/
*.py[cod]
.pytest_cache/
.venv/
venv/
data/
dist/
build/
*.spec
```

- [ ] **Step 2: Create package entry files**

Create `zipscan/__init__.py`:

```python
__version__ = "0.1.0"
```

Create `main.py`:

```python
from zipscan.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

Create `zipscan/paths.py`:

```python
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "zipscan.db"
CONFIG_PATH = DATA_DIR / "config.json"
LOGS_DIR = DATA_DIR / "logs"


def ensure_data_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
```

- [ ] **Step 3: Write path test**

Create `tests/test_config.py` with initial path test:

```python
from zipscan.paths import DATA_DIR, LOGS_DIR, ensure_data_dirs


def test_ensure_data_dirs_creates_runtime_dirs():
    ensure_data_dirs()
    assert DATA_DIR.exists()
    assert LOGS_DIR.exists()
```

- [ ] **Step 4: Run scaffold test**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_config.py -v
```

Expected: 1 test passes.

- [ ] **Step 5: Commit scaffold**

```powershell
git add requirements.txt pytest.ini .gitignore main.py zipscan/__init__.py zipscan/paths.py tests/test_config.py
git commit -m "chore: scaffold python project"
```

### Task 2: Logging and Config/UnRAR Detection

**Files:**
- Create: `zipscan/logger.py`
- Create: `zipscan/config.py`
- Create: `zipscan/dependencies.py`
- Modify: `tests/test_config.py`

- [ ] **Step 1: Add tests for config generation and fallback path detection**

Append to `tests/test_config.py`:

```python
from pathlib import Path

from zipscan.config import AppConfig, load_or_create_config
from zipscan.dependencies import COMMON_UNRAR_PATHS, find_existing_unrar_path


def test_default_config_contains_unrar_path_key(tmp_path):
    config_path = tmp_path / "config.json"
    config = load_or_create_config(config_path)
    assert isinstance(config, AppConfig)
    assert "unrar_path" in config.tools
    assert "table_preview_limit" in config.ui
    assert config.ui["table_preview_limit"] == 200


def test_user_unrar_path_is_common_windows_candidate():
    expected = Path(r"C:\Program Files (x86)\WinRAR\UnRAR.exe")
    assert expected in COMMON_UNRAR_PATHS


def test_find_existing_unrar_path_returns_none_for_missing_paths(tmp_path):
    missing = [tmp_path / "UnRAR.exe"]
    assert find_existing_unrar_path(common_paths=missing, search_path=False, search_registry=False) is None
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_config.py -v
```

Expected: imports fail because `zipscan.config` and `zipscan.dependencies` do not exist.

- [ ] **Step 3: Implement config loading**

Create `zipscan/config.py`:

```python
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .paths import CONFIG_PATH, ensure_data_dirs


@dataclass(frozen=True)
class AppConfig:
    tools: dict[str, str]
    ui: dict[str, int]
    scanner: dict[str, int]


DEFAULT_CONFIG = {
    "tools": {
        "unrar_path": "",
        "seven_zip_path": "",
    },
    "ui": {
        "table_preview_limit": 200,
    },
    "scanner": {
        "max_workers": 4,
    },
}


def _merge_defaults(raw: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    for section, values in raw.items():
        if isinstance(values, dict) and isinstance(merged.get(section), dict):
            merged[section].update(values)
        else:
            merged[section] = values
    return merged


def load_or_create_config(config_path: Path = CONFIG_PATH) -> AppConfig:
    ensure_data_dirs()
    if config_path.exists():
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        data = _merge_defaults(raw)
    else:
        data = json.loads(json.dumps(DEFAULT_CONFIG))
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return AppConfig(
        tools=dict(data["tools"]),
        ui=dict(data["ui"]),
        scanner=dict(data["scanner"]),
    )


def save_config(config: AppConfig, config_path: Path = CONFIG_PATH) -> None:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "tools": config.tools,
        "ui": config.ui,
        "scanner": config.scanner,
    }
    config_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
```

- [ ] **Step 4: Implement UnRAR detection**

Create `zipscan/dependencies.py`:

```python
import shutil
from pathlib import Path


COMMON_UNRAR_PATHS = [
    Path(r"C:\Program Files\WinRAR\UnRAR.exe"),
    Path(r"C:\Program Files (x86)\WinRAR\UnRAR.exe"),
]


def _registry_unrar_candidates() -> list[Path]:
    try:
        import winreg
    except ImportError:
        return []

    keys = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\WinRAR.exe",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\WinRAR.exe",
    ]
    candidates: list[Path] = []
    for key_name in keys:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_name) as key:
                value, _ = winreg.QueryValueEx(key, None)
                winrar_path = Path(value)
                candidates.append(winrar_path.parent / "UnRAR.exe")
        except OSError:
            continue
    return candidates


def find_existing_unrar_path(
    configured_path: str = "",
    common_paths: list[Path] | None = None,
    search_path: bool = True,
    search_registry: bool = True,
) -> Path | None:
    candidates: list[Path] = []
    if configured_path:
        candidates.append(Path(configured_path))
    if search_path:
        for name in ("UnRAR.exe", "unrar"):
            found = shutil.which(name)
            if found:
                candidates.append(Path(found))
    if search_registry:
        candidates.extend(_registry_unrar_candidates())
    candidates.extend(common_paths if common_paths is not None else COMMON_UNRAR_PATHS)
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate
    return None
```

- [ ] **Step 5: Implement logging**

Create `zipscan/logger.py`:

```python
import logging
import shutil
from datetime import datetime
from pathlib import Path

from .paths import LOGS_DIR, ensure_data_dirs


def setup_logger(name: str = "zipscan") -> Path:
    ensure_data_dirs()
    log_path = LOGS_DIR / f"zipscan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    latest_path = LOGS_DIR / "latest.log"
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    root.addHandler(stream_handler)
    logging.getLogger(name).info("log_start path=%s", log_path)
    if latest_path.exists():
        latest_path.unlink()
    shutil.copyfile(log_path, latest_path)
    return log_path
```

- [ ] **Step 6: Run config tests**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_config.py -v
```

Expected: all config tests pass.

- [ ] **Step 7: Commit config and logging**

```powershell
git add zipscan/config.py zipscan/dependencies.py zipscan/logger.py tests/test_config.py
git commit -m "feat: add config and dependency detection"
```

### Task 3: Database Schema and Search Queries

**Files:**
- Create: `zipscan/models.py`
- Create: `zipscan/database.py`
- Create: `zipscan/search.py`
- Create: `tests/test_database.py`
- Create: `tests/test_search.py`

- [ ] **Step 1: Write database and search tests**

Create `tests/test_database.py`:

```python
from pathlib import Path

from zipscan.database import Database
from zipscan.models import ArchiveRecord, EntryRecord


def test_database_creates_schema(tmp_path):
    db = Database(tmp_path / "test.db")
    tables = db.table_names()
    assert {"archives", "archive_entries", "scan_sessions"}.issubset(tables)
    db.close()


def test_replace_archive_removes_old_entries(tmp_path):
    db = Database(tmp_path / "test.db")
    archive = ArchiveRecord(
        file_path=str(tmp_path / "sample.zip"),
        file_name="sample.zip",
        file_size=100,
        modified_time=1,
        format="ZIP",
        entry_count=1,
        total_uncompressed_size=5,
        scan_status="success",
        error_message="",
        scanned_at=2,
    )
    first_id = db.replace_archive(archive, [EntryRecord("docs/a.txt", "a.txt", False, 5, 3)])
    second_id = db.replace_archive(archive, [EntryRecord("docs/b.txt", "b.txt", False, 6, 4)])
    rows = db.get_entries_for_archive(second_id, limit=200)
    assert first_id != second_id
    assert len(rows) == 1
    assert rows[0].entry_name == "b.txt"
    db.close()
```

Create `tests/test_search.py`:

```python
from zipscan.database import Database
from zipscan.models import ArchiveRecord, EntryRecord
from zipscan.search import SearchService


def _archive(path: str, name: str) -> ArchiveRecord:
    return ArchiveRecord(path, name, 100, 1, "ZIP", 2, 10, "success", "", 2)


def test_search_matches_archive_name_entry_name_and_entry_path(tmp_path):
    db = Database(tmp_path / "test.db")
    db.replace_archive(
        _archive(str(tmp_path / "合同资料.zip"), "合同资料.zip"),
        [
            EntryRecord("docs/合同.pdf", "合同.pdf", False, 10, 1),
            EntryRecord("docs/合同/", "合同", True, 0, 1),
        ],
    )
    service = SearchService(db)
    result = service.search("合同", limit=200)
    names = {row.name for row in result.rows}
    assert result.total_count >= 3
    assert "合同资料.zip" in names
    assert "合同.pdf" in names
    assert "合同" in names
    db.close()
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_database.py tests/test_search.py -v
```

Expected: imports fail because database, models, and search modules are not implemented.

- [ ] **Step 3: Implement models**

Create `zipscan/models.py`:

```python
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
    rows: list[SearchRow]


@dataclass(frozen=True)
class DatabaseStats:
    archive_count: int
    entry_count: int
    failed_count: int
```

- [ ] **Step 4: Implement database**

Create `zipscan/database.py` with methods required by tests and later tasks:

```python
import sqlite3
from pathlib import Path

from .models import ArchiveRecord, DatabaseStats, EntryRecord


class Database:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), timeout=60)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA busy_timeout=60000")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._create_schema()

    def _create_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS scan_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                root_path TEXT NOT NULL,
                started_at INTEGER,
                finished_at INTEGER,
                total_archives INTEGER DEFAULT 0,
                success_count INTEGER DEFAULT 0,
                failed_count INTEGER DEFAULT 0,
                cancelled INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS archives (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL UNIQUE,
                file_name TEXT NOT NULL,
                file_size INTEGER,
                modified_time INTEGER,
                format TEXT,
                entry_count INTEGER,
                total_uncompressed_size INTEGER,
                scan_status TEXT,
                error_message TEXT,
                scanned_at INTEGER
            );
            CREATE TABLE IF NOT EXISTS archive_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                archive_id INTEGER NOT NULL REFERENCES archives(id) ON DELETE CASCADE,
                entry_path TEXT NOT NULL,
                entry_name TEXT NOT NULL,
                is_directory INTEGER NOT NULL,
                size INTEGER,
                modified_time INTEGER
            );
            CREATE INDEX IF NOT EXISTS idx_archives_file_path ON archives(file_path);
            CREATE INDEX IF NOT EXISTS idx_archives_file_name ON archives(file_name);
            CREATE INDEX IF NOT EXISTS idx_entries_archive_id ON archive_entries(archive_id);
            CREATE INDEX IF NOT EXISTS idx_entries_name ON archive_entries(entry_name);
            CREATE INDEX IF NOT EXISTS idx_entries_path ON archive_entries(entry_path);
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def table_names(self) -> set[str]:
        rows = self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        return {row[0] for row in rows}

    def replace_archive(self, archive: ArchiveRecord, entries: list[EntryRecord]) -> int:
        with self.conn:
            old = self.conn.execute("SELECT id FROM archives WHERE file_path=?", (archive.file_path,)).fetchone()
            if old:
                self.conn.execute("DELETE FROM archives WHERE id=?", (old[0],))
            cursor = self.conn.execute(
                """
                INSERT INTO archives (
                    file_path, file_name, file_size, modified_time, format,
                    entry_count, total_uncompressed_size, scan_status, error_message, scanned_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    archive.file_path,
                    archive.file_name,
                    archive.file_size,
                    archive.modified_time,
                    archive.format,
                    archive.entry_count,
                    archive.total_uncompressed_size,
                    archive.scan_status,
                    archive.error_message,
                    archive.scanned_at,
                ),
            )
            archive_id = int(cursor.lastrowid)
            self.conn.executemany(
                """
                INSERT INTO archive_entries (
                    archive_id, entry_path, entry_name, is_directory, size, modified_time
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (archive_id, e.entry_path, e.entry_name, int(e.is_directory), e.size, e.modified_time)
                    for e in entries
                ],
            )
        return archive_id

    def get_entries_for_archive(self, archive_id: int, limit: int | None = None) -> list[EntryRecord]:
        sql = "SELECT entry_path, entry_name, is_directory, size, modified_time FROM archive_entries WHERE archive_id=? ORDER BY entry_path"
        params: list[object] = [archive_id]
        if limit is not None:
            sql += " LIMIT ?"
            params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        return [EntryRecord(row[0], row[1], bool(row[2]), row[3] or 0, row[4] or 0) for row in rows]

    def list_archives(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            """
            SELECT id, file_path, file_name, file_size, modified_time, format,
                   entry_count, total_uncompressed_size, scan_status, error_message, scanned_at
            FROM archives
            ORDER BY file_path
            """
        ).fetchall()

    def get_archive_preview(self, file_path: str, limit: int = 200) -> tuple[int, list[EntryRecord]]:
        archive_id = self.archive_id_by_path(file_path)
        if archive_id is None:
            return 0, []
        total = self.conn.execute("SELECT COUNT(*) FROM archive_entries WHERE archive_id=?", (archive_id,)).fetchone()[0]
        return int(total), self.get_entries_for_archive(archive_id, limit=limit)

    def archive_id_by_path(self, file_path: str) -> int | None:
        row = self.conn.execute("SELECT id FROM archives WHERE file_path=?", (file_path,)).fetchone()
        return int(row[0]) if row else None

    def stats(self) -> DatabaseStats:
        archive_count = self.conn.execute("SELECT COUNT(*) FROM archives").fetchone()[0]
        entry_count = self.conn.execute("SELECT COUNT(*) FROM archive_entries").fetchone()[0]
        failed_count = self.conn.execute("SELECT COUNT(*) FROM archives WHERE scan_status='failed'").fetchone()[0]
        return DatabaseStats(archive_count, entry_count, failed_count)
```

- [ ] **Step 5: Implement search service**

Create `zipscan/search.py`:

```python
from .database import Database
from .models import SearchResult, SearchRow


class SearchService:
    def __init__(self, db: Database):
        self.db = db

    def search(self, keyword: str, limit: int = 200) -> SearchResult:
        like = f"%{keyword}%"
        archive_rows = self.db.conn.execute(
            """
            SELECT COUNT(*) FROM archives
            WHERE file_name LIKE ? OR file_path LIKE ?
            """,
            (like, like),
        ).fetchone()[0]
        entry_rows = self.db.conn.execute(
            """
            SELECT COUNT(*) FROM archive_entries e
            JOIN archives a ON a.id = e.archive_id
            WHERE e.entry_name LIKE ? OR e.entry_path LIKE ?
            """,
            (like, like),
        ).fetchone()[0]
        total = int(archive_rows) + int(entry_rows)
        rows: list[SearchRow] = []
        for row in self.db.conn.execute(
            """
            SELECT file_name, file_path, file_size, modified_time
            FROM archives
            WHERE file_name LIKE ? OR file_path LIKE ?
            ORDER BY file_path
            LIMIT ?
            """,
            (like, like, limit),
        ).fetchall():
            rows.append(SearchRow("压缩包", row[0], "", row[0], row[1], row[2] or 0, row[3] or 0))
        remaining = max(0, limit - len(rows))
        if remaining:
            for row in self.db.conn.execute(
                """
                SELECT e.entry_name, e.entry_path, e.is_directory, e.size, e.modified_time, a.file_name, a.file_path
                FROM archive_entries e
                JOIN archives a ON a.id = e.archive_id
                WHERE e.entry_name LIKE ? OR e.entry_path LIKE ?
                ORDER BY a.file_path, e.entry_path
                LIMIT ?
                """,
                (like, like, remaining),
            ).fetchall():
                rows.append(
                    SearchRow(
                        "目录" if row[2] else "文件",
                        row[0],
                        row[1],
                        row[5],
                        row[6],
                        row[3] or 0,
                        row[4] or 0,
                    )
                )
        return SearchResult(total, rows)
```

- [ ] **Step 6: Run database/search tests**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_database.py tests/test_search.py -v
```

Expected: all tests pass.

- [ ] **Step 7: Commit database and search**

```powershell
git add zipscan/models.py zipscan/database.py zipscan/search.py tests/test_database.py tests/test_search.py
git commit -m "feat: add sqlite index and search"
```

### Task 4: Archive Parser for ZIP, RAR, and 7Z Metadata

**Files:**
- Create: `zipscan/archive_parser.py`
- Create: `tests/fixtures/make_fixtures.py`
- Create during test setup: `tests/fixtures/sample.zip`
- Modify: `tests/test_archive_parser.py`

- [ ] **Step 1: Add fixture generator and parser tests**

Create `tests/fixtures/make_fixtures.py`:

```python
from pathlib import Path
from zipfile import ZipFile


def create_sample_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as zf:
        zf.writestr("docs/合同.pdf", b"contract")
        zf.writestr("docs/合同/验收记录.docx", b"acceptance")
        zf.writestr("src/main.py", b"print('hello')")
        zf.writestr("README.txt", b"readme")
    return path
```

Create `tests/test_archive_parser.py`:

```python
from pathlib import Path
from zipfile import ZipFile

from tests.fixtures.make_fixtures import create_sample_zip
from zipscan.archive_parser import ArchiveParser, detect_archive_format


def test_detect_archive_format():
    assert detect_archive_format(Path("a.zip")) == "ZIP"
    assert detect_archive_format(Path("a.rar")) == "RAR"
    assert detect_archive_format(Path("a.7z")) == "7Z"


def test_parse_zip_reads_entries_without_extracting(tmp_path):
    zip_path = create_sample_zip(tmp_path / "sample.zip")
    result = ArchiveParser().parse(zip_path)
    names = {entry.entry_name for entry in result.entries}
    paths = {entry.entry_path for entry in result.entries}
    assert result.archive.format == "ZIP"
    assert "合同.pdf" in names
    assert "验收记录.docx" in names
    assert "docs/合同.pdf" in paths
    assert not (tmp_path / "docs").exists()


def test_parse_corrupt_zip_returns_failed_archive(tmp_path):
    bad = tmp_path / "corrupt.zip"
    bad.write_bytes(b"not a zip")
    result = ArchiveParser().parse(bad)
    assert result.archive.scan_status == "failed"
    assert result.entries == []
    assert result.archive.error_message
```

- [ ] **Step 2: Run parser tests to verify failure**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_archive_parser.py -v
```

Expected: import fails because parser does not exist.

- [ ] **Step 3: Implement archive parser**

Create `zipscan/archive_parser.py`:

```python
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
```

- [ ] **Step 4: Run parser tests**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_archive_parser.py -v
```

Expected: all ZIP parser tests pass.

- [ ] **Step 5: Commit parser**

```powershell
git add zipscan/archive_parser.py tests/fixtures/make_fixtures.py tests/test_archive_parser.py
git commit -m "feat: add archive metadata parser"
```

### Task 5: Scanner Service and CLI Commands

**Files:**
- Create: `zipscan/scanner.py`
- Create: `zipscan/cli.py`
- Create: `tests/test_scanner.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write scanner and CLI tests**

Create `tests/test_scanner.py`:

```python
from tests.fixtures.make_fixtures import create_sample_zip
from zipscan.database import Database
from zipscan.scanner import ScannerService


def test_scan_file_writes_archive_and_entries(tmp_path):
    sample = create_sample_zip(tmp_path / "sample.zip")
    db = Database(tmp_path / "test.db")
    result = ScannerService(db).scan_file(sample)
    stats = db.stats()
    assert result.archive.scan_status == "success"
    assert stats.archive_count == 1
    assert stats.entry_count >= 4
    db.close()


def test_scan_dir_finds_supported_archives(tmp_path):
    create_sample_zip(tmp_path / "a" / "one.zip")
    create_sample_zip(tmp_path / "b" / "two.zip")
    db = Database(tmp_path / "test.db")
    result = ScannerService(db).scan_dir(tmp_path)
    assert result.total_archives == 2
    assert result.success_count == 2
    assert db.stats().archive_count == 2
    db.close()
```

Create `tests/test_cli.py`:

```python
from tests.fixtures.make_fixtures import create_sample_zip
from zipscan.cli import run_cli


def test_cli_scan_file_search_and_stats(tmp_path, capsys):
    db_path = tmp_path / "test.db"
    sample = create_sample_zip(tmp_path / "sample.zip")
    assert run_cli(["--db", str(db_path), "scan-file", str(sample)]) == 0
    assert run_cli(["--db", str(db_path), "stats"]) == 0
    stats_output = capsys.readouterr().out
    assert "archives=1" in stats_output
    assert run_cli(["--db", str(db_path), "search", "合同"]) == 0
    search_output = capsys.readouterr().out
    assert "total=" in search_output
    assert "合同.pdf" in search_output
```

- [ ] **Step 2: Run tests to verify failure**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_scanner.py tests/test_cli.py -v
```

Expected: imports fail because scanner and CLI are not implemented.

- [ ] **Step 3: Implement scanner service**

Create `zipscan/scanner.py`:

```python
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
```

- [ ] **Step 4: Implement CLI**

Create `zipscan/cli.py`:

```python
import argparse
import sys
from pathlib import Path

from .config import load_or_create_config
from .database import Database
from .dependencies import find_existing_unrar_path
from .logger import setup_logger
from .paths import DB_PATH
from .scanner import ScannerService
from .search import SearchService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qt-zipscan")
    parser.add_argument("--db", default=str(DB_PATH))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("gui")
    scan_dir = sub.add_parser("scan-dir")
    scan_dir.add_argument("path")
    scan_file = sub.add_parser("scan-file")
    scan_file.add_argument("path")
    search = sub.add_parser("search")
    search.add_argument("keyword")
    sub.add_parser("stats")
    preview_search = sub.add_parser("preview-search")
    preview_search.add_argument("keyword")
    preview_archive = sub.add_parser("preview-archive")
    preview_archive.add_argument("path")
    return parser


def _open_db(args: argparse.Namespace) -> Database:
    return Database(Path(args.db))


def run_cli(argv: list[str]) -> int:
    setup_logger()
    args = build_parser().parse_args(argv)
    config = load_or_create_config()
    unrar = find_existing_unrar_path(config.tools.get("unrar_path", ""))
    unrar_path = str(unrar) if unrar else ""
    if args.command == "gui":
        from gui.main_window import run_gui
        return run_gui()
    db = _open_db(args)
    try:
        if args.command == "scan-file":
            path = Path(args.path)
            if not path.exists():
                print(f"file_not_found path={path}")
                return 2
            result = ScannerService(db, unrar_path=unrar_path).scan_file(path)
            print(f"status={result.archive.scan_status} entries={result.archive.entry_count} path={path}")
            return 0 if result.archive.scan_status == "success" else 3
        if args.command == "scan-dir":
            path = Path(args.path)
            if not path.exists():
                print(f"dir_not_found path={path}")
                return 2
            result = ScannerService(db, unrar_path=unrar_path).scan_dir(path)
            print(f"total={result.total_archives} success={result.success_count} failed={result.failed_count}")
            return 0
        if args.command == "search":
            result = SearchService(db).search(args.keyword, limit=200)
            print(f"total={result.total_count} shown={len(result.rows)}")
            for row in result.rows:
                print(f"{row.match_type}\t{row.name}\t{row.entry_path}\t{row.archive_path}")
            return 0
        if args.command == "stats":
            stats = db.stats()
            print(f"archives={stats.archive_count} entries={stats.entry_count} failed={stats.failed_count}")
            return 0
        if args.command in {"preview-search", "preview-archive"}:
            from .report import ReportPreviewer
            previewer = ReportPreviewer(db)
            if args.command == "preview-search":
                path = previewer.preview_search(args.keyword)
            else:
                path = previewer.preview_archive(args.path)
            print(f"html={path}")
            return 0 if path.exists() else 5
    finally:
        db.close()
    return 1


def main(argv: list[str] | None = None) -> int:
    return run_cli(sys.argv[1:] if argv is None else argv)
```

- [ ] **Step 5: Run scanner and CLI tests**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_scanner.py tests/test_cli.py -v
```

Expected: scanner test passes; CLI preview commands may still fail until report task, but scan/search/stats tests pass.

- [ ] **Step 6: Commit scanner and CLI**

```powershell
git add zipscan/scanner.py zipscan/cli.py tests/test_scanner.py tests/test_cli.py
git commit -m "feat: add scanner service and cli"
```

### Task 6: HTML Preview Reports

**Files:**
- Create: `zipscan/formatter.py`
- Create: `zipscan/report.py`
- Create: `tests/test_report.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Write report tests**

Create `tests/test_report.py`:

```python
from tests.fixtures.make_fixtures import create_sample_zip
from zipscan.database import Database
from zipscan.report import ReportPreviewer
from zipscan.scanner import ScannerService


def test_preview_archive_creates_html_with_full_archive_data(tmp_path):
    sample = create_sample_zip(tmp_path / "sample.zip")
    db = Database(tmp_path / "test.db")
    ScannerService(db).scan_file(sample)
    path = ReportPreviewer(db, temp_dir=tmp_path).preview_archive(str(sample))
    html = path.read_text(encoding="utf-8")
    assert path.exists()
    assert "sample.zip" in html
    assert "docs/合同.pdf" in html
    db.close()


def test_preview_search_creates_html_with_keyword_results(tmp_path):
    sample = create_sample_zip(tmp_path / "sample.zip")
    db = Database(tmp_path / "test.db")
    ScannerService(db).scan_file(sample)
    path = ReportPreviewer(db, temp_dir=tmp_path).preview_search("合同")
    html = path.read_text(encoding="utf-8")
    assert path.exists()
    assert "搜索结果" in html
    assert "合同.pdf" in html
    db.close()
```

- [ ] **Step 2: Run report tests to verify failure**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_report.py -v
```

Expected: import fails because report module does not exist.

- [ ] **Step 3: Implement formatter helpers**

Create `zipscan/formatter.py`:

```python
from html import escape


def format_size(size: int) -> str:
    value = float(size or 0)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(value) < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


def html_escape(value: object) -> str:
    return escape(str(value), quote=True)
```

- [ ] **Step 4: Implement report previewer**

Create `zipscan/report.py`:

```python
import tempfile
import time
from pathlib import Path

from .database import Database
from .formatter import format_size, html_escape
from .search import SearchService


class ReportPreviewer:
    def __init__(self, db: Database, temp_dir: str | Path | None = None):
        self.db = db
        self.temp_dir = Path(temp_dir) if temp_dir else Path(tempfile.gettempdir())

    def preview_archive(self, archive_path: str) -> Path:
        archive_id = self.db.archive_id_by_path(archive_path)
        if archive_id is None:
            raise ValueError(f"archive not indexed: {archive_path}")
        entries = self.db.get_entries_for_archive(archive_id, limit=None)
        rows = "".join(
            f"<tr><td>{'目录' if e.is_directory else '文件'}</td><td>{html_escape(e.entry_name)}</td><td>{html_escape(e.entry_path)}</td><td>{format_size(e.size)}</td></tr>"
            for e in entries
        )
        html = self._page(
            "压缩包完整内容报告",
            f"<p>压缩包：{html_escape(archive_path)}</p><p>完整条目数：{len(entries)}</p><table><thead><tr><th>类型</th><th>名称</th><th>内部路径</th><th>大小</th></tr></thead><tbody>{rows}</tbody></table>",
        )
        return self._write("zipscan_preview", html)

    def preview_search(self, keyword: str) -> Path:
        result = SearchService(self.db).search(keyword, limit=1_000_000)
        rows = "".join(
            f"<tr><td>{html_escape(r.match_type)}</td><td>{html_escape(r.name)}</td><td>{html_escape(r.entry_path)}</td><td>{html_escape(r.archive_name)}</td><td>{html_escape(r.archive_path)}</td><td>{format_size(r.size)}</td></tr>"
            for r in result.rows
        )
        html = self._page(
            f"搜索结果：{html_escape(keyword)}",
            f"<p>完整命中数：{result.total_count}</p><table><thead><tr><th>类型</th><th>名称</th><th>内部路径</th><th>所属压缩包</th><th>压缩包路径</th><th>大小</th></tr></thead><tbody>{rows}</tbody></table>",
        )
        return self._write("zipscan_search", html)

    def _page(self, title: str, body: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{html_escape(title)}</title>
<style>body{{font-family:Microsoft YaHei,Arial,sans-serif;background:#f4f7fb;color:#17202c;margin:24px}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d9e2ee;padding:8px;text-align:left;font-size:13px}}th{{background:#eef3f9}}</style>
</head><body><h1>{html_escape(title)}</h1><p>生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}</p>{body}</body></html>"""

    def _write(self, prefix: str, html: str) -> Path:
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        path = self.temp_dir / f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}.html"
        path.write_text(html, encoding="utf-8")
        return path
```

- [ ] **Step 5: Run report and CLI tests**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_report.py tests/test_cli.py -v
```

Expected: all tests pass.

- [ ] **Step 6: Commit report generation**

```powershell
git add zipscan/formatter.py zipscan/report.py tests/test_report.py tests/test_cli.py
git commit -m "feat: add html preview reports"
```

### Task 7: GUI Main Window Layout and Non-Blocking Workers

**Files:**
- Create: `gui/__init__.py`
- Create: `gui/table_models.py`
- Create: `gui/archive_tree.py`
- Create: `gui/scan_worker.py`
- Create: `gui/main_window.py`
- Modify: `zipscan/cli.py`

- [ ] **Step 1: Create GUI package file**

Create `gui/__init__.py`:

```python
```

- [ ] **Step 2: Implement table models with 200-row preview limit**

Create `gui/table_models.py`:

```python
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt


class SimpleTableModel(QAbstractTableModel):
    def __init__(self, headers: list[str], rows: list[list[object]] | None = None):
        super().__init__()
        self.headers = headers
        self.rows = rows or []

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self.rows)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.headers)

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid() or role != Qt.DisplayRole:
            return None
        return str(self.rows[index.row()][index.column()])

    def headerData(self, section: int, orientation: Qt.Orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.headers[section]
        return None

    def set_rows(self, rows: list[list[object]]) -> None:
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()
```

- [ ] **Step 3: Implement archive tree helper**

Create `gui/archive_tree.py`:

```python
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem


def populate_archive_tree(tree: QTreeWidget, archive_rows) -> None:
    tree.clear()
    roots: dict[str, QTreeWidgetItem] = {}
    dirs: dict[str, QTreeWidgetItem] = {}
    for row in archive_rows:
        file_path = Path(row["file_path"])
        drive = file_path.drive or "本地"
        root = roots.get(drive)
        if root is None:
            root = QTreeWidgetItem([drive])
            roots[drive] = root
            tree.addTopLevelItem(root)
        parent = root
        current = drive
        for part in file_path.parent.parts[1:]:
            current = str(Path(current) / part)
            item = dirs.get(current)
            if item is None:
                item = QTreeWidgetItem([part])
                dirs[current] = item
                parent.addChild(item)
            parent = item
        archive_item = QTreeWidgetItem([file_path.name])
        archive_item.setData(0, Qt.UserRole, str(file_path))
        if row["scan_status"] == "failed":
            archive_item.setText(0, f"{file_path.name}  失败")
        parent.addChild(archive_item)
    for index in range(tree.topLevelItemCount()):
        tree.topLevelItem(index).setExpanded(True)
```

- [ ] **Step 4: Implement worker classes**

Create `gui/scan_worker.py`:

```python
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from zipscan.database import Database
from zipscan.paths import DB_PATH
from zipscan.report import ReportPreviewer
from zipscan.scanner import ScannerService
from zipscan.search import SearchService


class ScanFileWorker(QThread):
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, file_path: str, db_path: str = str(DB_PATH), unrar_path: str = ""):
        super().__init__()
        self.file_path = file_path
        self.db_path = db_path
        self.unrar_path = unrar_path

    def run(self):
        db = Database(self.db_path)
        try:
            result = ScannerService(db, self.unrar_path).scan_file(Path(self.file_path))
            if result.archive.scan_status == "success":
                self.finished_ok.emit(f"扫描完成：{result.archive.entry_count} 条")
            else:
                self.failed.emit(result.archive.error_message)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            db.close()


class SearchWorker(QThread):
    results_ready = Signal(int, list)
    failed = Signal(str)

    def __init__(self, keyword: str, db_path: str = str(DB_PATH)):
        super().__init__()
        self.keyword = keyword
        self.db_path = db_path

    def run(self):
        db = Database(self.db_path)
        try:
            result = SearchService(db).search(self.keyword, limit=200)
            rows = [[r.match_type, r.name, r.entry_path, r.archive_name, r.archive_path, r.size, r.modified_time] for r in result.rows]
            self.results_ready.emit(result.total_count, rows)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            db.close()


class ReportWorker(QThread):
    report_ready = Signal(str)
    failed = Signal(str)

    def __init__(self, mode: str, value: str, db_path: str = str(DB_PATH)):
        super().__init__()
        self.mode = mode
        self.value = value
        self.db_path = db_path

    def run(self):
        db = Database(self.db_path)
        try:
            previewer = ReportPreviewer(db)
            if self.mode == "archive":
                path = previewer.preview_archive(self.value)
            else:
                path = previewer.preview_search(self.value)
            self.report_ready.emit(str(path))
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            db.close()
```

- [ ] **Step 5: Implement GUI shell matching prototype**

Create `gui/main_window.py` with a minimal but functional PySide6 window:

```python
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QProgressBar, QSplitter, QTabWidget, QTableView,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .archive_tree import populate_archive_tree
from .scan_worker import ReportWorker, ScanFileWorker, SearchWorker
from .table_models import SimpleTableModel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Qt-ZipScan 压缩包索引工具")
        self.resize(1280, 760)
        self.selected_archive_path = ""
        self.scan_worker = None
        self.search_worker = None
        self.report_worker = None
        self._build_ui()

    def _build_ui(self):
        root = QWidget()
        layout = QVBoxLayout(root)
        top = QHBoxLayout()
        self.source = QLineEdit("D:\\资料归档")
        self.source.setReadOnly(True)
        choose = QPushButton("选择目录")
        add_file = QPushButton("添加文件")
        scan = QPushButton("开始扫描")
        cancel = QPushButton("取消扫描")
        choose.clicked.connect(self.choose_dir)
        add_file.clicked.connect(self.add_file)
        scan.clicked.connect(self.start_scan)
        cancel.clicked.connect(lambda: self.status.setText("已请求取消，当前文件结束后停止"))
        for widget in [QLabel("扫描来源"), self.source, choose, add_file, scan, cancel]:
            top.addWidget(widget)
        layout.addLayout(top)
        self.status = QLabel("就绪")
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        layout.addWidget(self.status)
        layout.addWidget(self.progress)
        splitter = QSplitter(Qt.Horizontal)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("已扫描目录 / 压缩包库")
        self.tree.itemClicked.connect(self.on_tree_clicked)
        splitter.addWidget(self.tree)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入压缩包名、内部文件名或目录名")
        search_btn = QPushButton("搜索")
        clear_btn = QPushButton("清空")
        preview_btn = QPushButton("预览报告")
        search_btn.clicked.connect(self.search)
        clear_btn.clicked.connect(self.clear_search)
        preview_btn.clicked.connect(self.preview_report)
        for widget in [QLabel("搜索"), self.search_input, search_btn, clear_btn, preview_btn]:
            search_row.addWidget(widget)
        right_layout.addLayout(search_row)
        self.tabs = QTabWidget()
        self.content_table = QTableView()
        self.search_table = QTableView()
        self.content_model = SimpleTableModel(["类型", "名称", "内部路径", "大小", "修改时间"])
        self.search_model = SimpleTableModel(["类型", "名称", "内部路径", "所属压缩包", "压缩包路径", "大小", "修改时间"])
        self.content_table.setModel(self.content_model)
        self.search_table.setModel(self.search_model)
        self.tabs.addTab(self.content_table, "压缩包内容")
        self.tabs.addTab(self.search_table, "搜索结果")
        right_layout.addWidget(self.tabs)
        self.note = QLabel("GUI 表格最多显示 200 条，完整结果请用预览报告查看。")
        right_layout.addWidget(self.note)
        splitter.addWidget(right)
        splitter.setSizes([340, 940])
        layout.addWidget(splitter, 1)
        self.setCentralWidget(root)
        self._load_archive_tree()

    def _load_archive_tree(self):
        from zipscan.database import Database
        from zipscan.paths import DB_PATH
        db = Database(DB_PATH)
        try:
            rows = db.list_archives()
            populate_archive_tree(self.tree, rows)
        finally:
            db.close()

    def choose_dir(self):
        path = QFileDialog.getExistingDirectory(self, "选择扫描目录")
        if path:
            self.source.setText(path)

    def add_file(self):
        files, _ = QFileDialog.getOpenFileNames(self, "添加压缩文件", "", "Archives (*.zip *.rar *.7z)")
        if files:
            self.selected_archive_path = files[0]
            self.source.setText(f"已添加 {len(files)} 个压缩文件")

    def start_scan(self):
        if not self.selected_archive_path:
            QMessageBox.information(self, "提示", "请先通过“添加文件”选择一个压缩包进行第一版验证。")
            return
        self.status.setText(f"正在扫描：{self.selected_archive_path}")
        self.progress.setRange(0, 0)
        self.scan_worker = ScanFileWorker(self.selected_archive_path)
        self.scan_worker.finished_ok.connect(self.on_scan_ok)
        self.scan_worker.failed.connect(self.on_error)
        self.scan_worker.start()

    def on_scan_ok(self, message: str):
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        self.status.setText(message)
        self._load_archive_tree()

    def on_tree_clicked(self, item: QTreeWidgetItem):
        path = item.data(0, Qt.UserRole)
        if path:
            from zipscan.database import Database
            from zipscan.paths import DB_PATH
            self.selected_archive_path = path
            db = Database(DB_PATH)
            try:
                total, entries = db.get_archive_preview(path, limit=200)
            finally:
                db.close()
            rows = [["目录" if e.is_directory else "文件", e.entry_name, e.entry_path, e.size, e.modified_time] for e in entries]
            self.content_model.set_rows(rows)
            hidden = max(0, total - len(rows))
            self.note.setText(f"内部条目 {total} 条，界面显示 {len(rows)} 条，还有 {hidden} 条未显示。")
            self.tabs.setCurrentIndex(0)

    def search(self):
        keyword = self.search_input.text().strip()
        if not keyword:
            return
        self.status.setText(f"搜索中：{keyword}")
        self.search_worker = SearchWorker(keyword)
        self.search_worker.results_ready.connect(self.on_search_results)
        self.search_worker.failed.connect(self.on_error)
        self.search_worker.start()

    def on_search_results(self, total: int, rows: list):
        self.search_model.set_rows(rows)
        self.tabs.setCurrentIndex(1)
        hidden = max(0, total - len(rows))
        self.note.setText(f"共命中 {total} 条，界面显示 {len(rows)} 条，还有 {hidden} 条未显示。")
        self.status.setText("搜索完成")

    def clear_search(self):
        self.search_input.clear()
        self.search_model.set_rows([])
        self.note.setText("GUI 表格最多显示 200 条，完整结果请用预览报告查看。")

    def preview_report(self):
        if self.tabs.currentIndex() == 1:
            value = self.search_input.text().strip()
            mode = "search"
        else:
            value = self.selected_archive_path
            mode = "archive"
        if not value:
            QMessageBox.information(self, "提示", "当前没有可预览的内容。")
            return
        self.report_worker = ReportWorker(mode, value)
        self.report_worker.report_ready.connect(lambda path: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
        self.report_worker.failed.connect(self.on_error)
        self.report_worker.start()

    def on_error(self, message: str):
        self.progress.setRange(0, 100)
        self.status.setText("操作失败")
        QMessageBox.critical(self, "错误", message)


def run_gui() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
```

- [ ] **Step 6: Smoke-test GUI import**

Run:

```powershell
& "C:\Python\Python313\python.exe" -c "from gui.main_window import MainWindow; print('gui import ok')"
```

Expected: prints `gui import ok`.

- [ ] **Step 7: Commit GUI skeleton**

```powershell
git add gui/__init__.py gui/table_models.py gui/archive_tree.py gui/scan_worker.py gui/main_window.py zipscan/cli.py
git commit -m "feat: add pyside gui shell"
```

### Task 8: Full Automated Tests and Real Archive CLI Verification

**Files:**
- Modify: `tests/test_cli.py`
- Create: `tests/test_real_archive_optional.py`

- [ ] **Step 1: Add optional real archive integration test**

Create `tests/test_real_archive_optional.py`:

```python
from pathlib import Path

import pytest

from zipscan.cli import run_cli


REAL_ARCHIVE = Path(r"J:\Downloads\笔趣阁全站网络小说合集 31w本\武侠修真.zip")


@pytest.mark.skipif(not REAL_ARCHIVE.exists(), reason="用户提供的真实测试压缩包不存在")
def test_real_archive_scan_search_and_preview(tmp_path):
    db_path = tmp_path / "real.db"
    assert run_cli(["--db", str(db_path), "scan-file", str(REAL_ARCHIVE)]) == 0
    assert run_cli(["--db", str(db_path), "stats"]) == 0
    assert run_cli(["--db", str(db_path), "search", "修真"]) == 0
    assert run_cli(["--db", str(db_path), "preview-search", "修真"]) == 0
```

- [ ] **Step 2: Run complete test suite**

Run:

```powershell
& "C:\Python\Python313\python.exe" -m pytest -v
```

Expected: all non-optional tests pass. Optional real archive test runs if the `J:` archive exists; otherwise it is skipped with an explicit reason.

- [ ] **Step 3: Run CLI verification against real archive when present**

Run only if `J:\Downloads\笔趣阁全站网络小说合集 31w本\武侠修真.zip` exists:

```powershell
& "C:\Python\Python313\python.exe" main.py scan-file "J:\Downloads\笔趣阁全站网络小说合集 31w本\武侠修真.zip"
& "C:\Python\Python313\python.exe" main.py stats
& "C:\Python\Python313\python.exe" main.py search "修真"
& "C:\Python\Python313\python.exe" main.py preview-search "修真"
```

Expected:

- `scan-file` exits 0 and prints `status=success`.
- `stats` exits 0 and prints archive count at least 1.
- `search 修真` exits 0 and prints `total=`.
- `preview-search 修真` exits 0 and prints `html=<path>`.
- Latest log under `data/logs/` contains scan, search, report events.

- [ ] **Step 4: Commit integration test**

```powershell
git add tests/test_real_archive_optional.py tests/test_cli.py
git commit -m "test: add cli integration verification"
```

### Task 9: GUI Manual Verification Pass

**Files:**
- No code files required unless smoke test finds a GUI issue.

- [ ] **Step 1: Launch GUI**

Run:

```powershell
& "C:\Python\Python313\python.exe" main.py gui
```

Expected:

- Main window opens.
- Window title is `Qt-ZipScan 压缩包索引工具`.
- Top scan bar exists.
- Left tree exists.
- Right tabs show `压缩包内容` and `搜索结果`.

- [ ] **Step 2: Verify add-file scan path**

Use `添加文件` to select:

```text
J:\Downloads\笔趣阁全站网络小说合集 31w本\武侠修真.zip
```

Expected:

- Source input shows files were added.
- Click `开始扫描`.
- Progress switches to busy mode.
- Window remains movable and responsive.
- On completion, status displays scanned entry count or error message.

- [ ] **Step 3: Verify search path**

In search input, enter:

```text
修真
```

Click `搜索`.

Expected:

- UI switches to `搜索结果` tab.
- Table displays at most 200 rows.
- Note displays total count and hidden count.

- [ ] **Step 4: Verify report preview path**

Click `预览报告` from search results.

Expected:

- Browser opens a `file:///.../zipscan_search_*.html` path.
- HTML includes `搜索结果` and the keyword.
- GUI remains responsive.

- [ ] **Step 5: Record result in final response**

Report:

- Test commands run.
- Whether real archive existed.
- Log file path.
- HTML preview path.
- Any failures and fixes.

### Task 10: Final Quality Gate

**Files:**
- Modify files only if verification finds issues.

- [ ] **Step 1: Run all automated tests**

```powershell
& "C:\Python\Python313\python.exe" -m pytest -v
```

Expected: pass or explicit skip for missing external real archive.

- [ ] **Step 2: Run CLI smoke tests with fixture data**

```powershell
& "C:\Python\Python313\python.exe" -m pytest tests/test_cli.py -v
```

Expected: pass.

- [ ] **Step 3: Check git status**

```powershell
git status --short
```

Expected: no uncommitted changes after final commit.

- [ ] **Step 4: Commit any final fixes**

If fixes were required:

```powershell
git add <changed-files>
git commit -m "fix: stabilize zipscan verification"
```

- [ ] **Step 5: Final handoff response**

Include:

- Commands executed.
- Test results.
- CLI output summary.
- GUI verification summary.
- Known limitations from spec: no nested archives, no extraction, no formal export, GUI table preview limited to 200 rows.

## Spec Coverage Checklist

| Spec Requirement | Implemented By |
|---|---|
| PySide6 GUI | Task 7, Task 9 |
| ZIP/RAR/7Z metadata scanning | Task 4, Task 5 |
| UnRAR config file and fallback detection | Task 2 |
| SQLite schema and replacement scan semantics | Task 3 |
| Search archive name, entry name, entry path | Task 3, Task 5 |
| GUI table limited to 200 rows | Task 7 |
| HTML preview from complete DB data | Task 6 |
| Logs under `data/logs/` | Task 2, Task 8 |
| CLI equivalent commands | Task 5, Task 6 |
| Self-test with fixture and real archive path | Task 8, Task 10 |
| UI non-blocking work via QThread | Task 7 |

## Execution Notes

- Do not install Python or Node. Use the existing Python path: `C:\Python\Python313\python.exe`.
- Do not use `node` directly in implementation commands.
- Do not commit generated runtime data under `data/`; `.gitignore` excludes it.
- Keep GUI table rendering capped at 200 rows. HTML preview can include complete database query results.
- RAR support depends on `data/config.json` resolving `tools.unrar_path`, with `C:\Program Files (x86)\WinRAR\UnRAR.exe` as a default candidate path.
