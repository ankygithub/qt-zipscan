import argparse
import logging
import sys
from pathlib import Path

from .config import load_or_create_config
from .database import Database
from .dependencies import find_existing_unrar_path
from .logger import setup_logger
from .paths import DB_PATH
from .scanner import ScannerService
from .search import SearchService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qt-zipscan")
    parser.add_argument("--db", default=str(DB_PATH))
    sub = parser.add_subparsers(dest="command", required=False)
    sub.add_parser("gui")
    scan_dir = sub.add_parser("scan-dir")
    scan_dir.add_argument("path")
    scan_file = sub.add_parser("scan-file")
    scan_file.add_argument("path")
    search = sub.add_parser("search")
    search.add_argument("keyword")
    sub.add_parser("stats")
    preview_search = sub.add_parser("preview-search")
    preview_search.add_argument("keyword")
    preview_archive = sub.add_parser("preview-archive")
    preview_archive.add_argument("path")
    return parser


def _open_db(args: argparse.Namespace) -> Database:
    return Database(Path(args.db))


def run_cli(argv: list[str]) -> int:
    logger = logging.getLogger("zipscan.cli")
    logger.info("cli entry argv=%s", argv)
    setup_logger()
    logger = logging.getLogger("zipscan.cli")
    logger.info("logger ready")
    args = build_parser().parse_args(argv)
    if args.command is None:
        args.command = "gui"
    logger.info("parsed args command=%s", args.command)
    config = load_or_create_config()
    logger.info("config loaded")
    unrar = find_existing_unrar_path(config.tools.get("unrar_path", ""))
    unrar_path = str(unrar) if unrar else ""
    logger.info("unrar_path=%s", unrar_path)
    if args.command == "gui":
        logger.info("launching gui")
        from gui.main_window import run_gui
        return run_gui()
    db = _open_db(args)
    try:
        if args.command == "scan-file":
            path = Path(args.path)
            if not path.exists():
                print(f"file_not_found path={path}")
                return 2
            result = ScannerService(db, unrar_path=unrar_path).scan_file(path)
            print(f"status={result.archive.scan_status} entries={result.archive.entry_count} path={path}")
            return 0 if result.archive.scan_status == "success" else 3
        if args.command == "scan-dir":
            path = Path(args.path)
            if not path.exists():
                print(f"dir_not_found path={path}")
                return 2
            result = ScannerService(db, unrar_path=unrar_path).scan_dir(path)
            print(f"total={result.total_archives} success={result.success_count} failed={result.failed_count}")
            return 0
        if args.command == "search":
            result = SearchService(db).search(args.keyword, limit=200)
            print(f"total={result.total_count} shown={len(result.rows)}")
            for row in result.rows:
                print(f"{row.match_type}\t{row.name}\t{row.entry_path}\t{row.archive_path}")
            return 0
        if args.command == "stats":
            stats = db.stats()
            print(f"archives={stats.archive_count} entries={stats.entry_count} failed={stats.failed_count}")
            return 0
        if args.command in {"preview-search", "preview-archive"}:
            from .report import ReportPreviewer
            previewer = ReportPreviewer(db)
            if args.command == "preview-search":
                path = previewer.preview_search(args.keyword)
            else:
                path = previewer.preview_archive(args.path)
            print(f"html={path}")
            return 0 if path.exists() else 5
    finally:
        db.close()
    return 1


def main(argv: list[str] | None = None) -> int:
    return run_cli(sys.argv[1:] if argv is None else argv)
