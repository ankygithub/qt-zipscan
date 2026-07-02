import sys
import traceback


def _write_emergency_log(message: str) -> None:
    """在日志系统初始化前，把致命错误写到 data/logs/crash.log。"""
    try:
        from pathlib import Path

        log_path = Path(__file__).resolve().parent / "data" / "logs" / "crash.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(f"{message}\n")
    except Exception:
        pass


try:
    from zipscan.cli import main

    raise SystemExit(main())
except Exception:
    crash = traceback.format_exc()
    _write_emergency_log(crash)
    raise
