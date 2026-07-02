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
