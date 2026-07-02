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
