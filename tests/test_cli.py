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


def test_cli_preview_search(tmp_path, capsys):
    db_path = tmp_path / "test.db"
    sample = create_sample_zip(tmp_path / "sample.zip")
    assert run_cli(["--db", str(db_path), "scan-file", str(sample)]) == 0
    assert run_cli(["--db", str(db_path), "preview-search", "合同"]) == 0
    output = capsys.readouterr().out
    assert "html=" in output
