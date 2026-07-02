from zipscan.paths import DATA_DIR, LOGS_DIR, ensure_data_dirs


def test_ensure_data_dirs_creates_runtime_dirs():
    ensure_data_dirs()
    assert DATA_DIR.exists()
    assert LOGS_DIR.exists()
