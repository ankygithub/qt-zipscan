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
