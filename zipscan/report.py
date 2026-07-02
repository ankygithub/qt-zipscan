import tempfile
import time
from pathlib import Path

from .database import Database
from .formatter import format_size, html_escape
from .search import SearchService


class ReportPreviewer:
    def __init__(self, db: Database, temp_dir: str | Path | None = None):
        self.db = db
        self.temp_dir = Path(temp_dir) if temp_dir else Path(tempfile.gettempdir())

    def preview_archive(self, archive_path: str) -> Path:
        archive_id = self.db.archive_id_by_path(archive_path)
        if archive_id is None:
            raise ValueError(f"archive not indexed: {archive_path}")
        entries = self.db.get_entries_for_archive(archive_id, limit=None)
        rows = "".join(
            f"<tr><td>{'目录' if e.is_directory else '文件'}</td><td>{html_escape(e.entry_name)}</td><td>{html_escape(e.entry_path)}</td><td>{format_size(e.size)}</td></tr>"
            for e in entries
        )
        html = self._page(
            "压缩包完整内容报告",
            f"<p>压缩包：{html_escape(archive_path)}</p><p>完整条目数：{len(entries)}</p><table><thead><tr><th>类型</th><th>名称</th><th>内部路径</th><th>大小</th></tr></thead><tbody>{rows}</tbody></table>",
        )
        return self._write("zipscan_preview", html)

    def preview_search(self, keyword: str) -> Path:
        result = SearchService(self.db).search(keyword, limit=1_000_000)
        rows = "".join(
            f"<tr><td>{html_escape(r.match_type)}</td><td>{html_escape(r.name)}</td><td>{html_escape(r.entry_path)}</td><td>{html_escape(r.archive_name)}</td><td>{html_escape(r.archive_path)}</td><td>{format_size(r.size)}</td></tr>"
            for r in result.rows
        )
        html = self._page(
            f"搜索结果：{html_escape(keyword)}",
            f"<p>完整命中数：{result.total_count}</p><table><thead><tr><th>类型</th><th>名称</th><th>内部路径</th><th>所属压缩包</th><th>压缩包路径</th><th>大小</th></tr></thead><tbody>{rows}</tbody></table>",
        )
        return self._write("zipscan_search", html)

    def _page(self, title: str, body: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{html_escape(title)}</title>
<style>body{{font-family:Microsoft YaHei,Arial,sans-serif;background:#f4f7fb;color:#17202c;margin:24px}}table{{width:100%;border-collapse:collapse;background:#fff}}th,td{{border:1px solid #d9e2ee;padding:8px;text-align:left;font-size:13px}}th{{background:#eef3f9}}</style>
</head><body><h1>{html_escape(title)}</h1><p>生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}</p>{body}</body></html>"""

    def _write(self, prefix: str, html: str) -> Path:
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        path = self.temp_dir / f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}.html"
        path.write_text(html, encoding="utf-8")
        return path
