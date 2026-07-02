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
