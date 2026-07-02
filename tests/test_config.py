from pathlib import Path

from zipscan.paths import DATA_DIR, LOGS_DIR, ensure_data_dirs


def test_ensure_data_dirs_creates_runtime_dirs():
    ensure_data_dirs()
    assert DATA_DIR.exists()
    assert LOGS_DIR.exists()


def test_default_config_contains_unrar_path_key(tmp_path):
    from zipscan.config import AppConfig, load_or_create_config

    config_path = tmp_path / "config.json"
    config = load_or_create_config(config_path)
    assert isinstance(config, AppConfig)
    assert "unrar_path" in config.tools
    assert "table_preview_limit" in config.ui
    assert config.ui["table_preview_limit"] == 200


def test_user_unrar_path_is_common_windows_candidate():
    from zipscan.dependencies import COMMON_UNRAR_PATHS

    expected = Path(r"C:\Program Files (x86)\WinRAR\UnRAR.exe")
    assert expected in COMMON_UNRAR_PATHS


def test_find_existing_unrar_path_returns_none_for_missing_paths(tmp_path):
    from zipscan.dependencies import find_existing_unrar_path

    missing = [tmp_path / "UnRAR.exe"]
    assert find_existing_unrar_path(common_paths=missing, search_path=False, search_registry=False) is None
