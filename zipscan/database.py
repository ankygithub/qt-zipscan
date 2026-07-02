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
