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
