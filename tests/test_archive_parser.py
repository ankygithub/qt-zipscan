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
