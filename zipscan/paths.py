import sys
from pathlib import Path


def _resolve_project_root() -> Path:
    # PyInstaller 打包后的 exe 运行时，数据目录应跟随 exe 所在目录
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        return exe_dir
    return Path(__file__).resolve().parent.parent


PROJECT_ROOT = _resolve_project_root()
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "zipscan.db"
CONFIG_PATH = DATA_DIR / "config.json"
LOGS_DIR = DATA_DIR / "logs"


def ensure_data_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
