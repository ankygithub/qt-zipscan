import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path

from .paths import LOGS_DIR, ensure_data_dirs


def _has_valid_stdout() -> bool:
    """PyInstaller --noconsole 模式下 sys.stdout 可能为 None。"""
    return sys.stdout is not None and hasattr(sys.stdout, "write")


def setup_logger(name: str = "zipscan") -> Path:
    ensure_data_dirs()
    log_path = LOGS_DIR / f"zipscan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    latest_path = LOGS_DIR / "latest.log"
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)
    if _has_valid_stdout():
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        root.addHandler(stream_handler)
    logging.getLogger(name).info("log_start path=%s", log_path)
    if latest_path.exists():
        latest_path.unlink()
    shutil.copyfile(log_path, latest_path)
    return log_path
