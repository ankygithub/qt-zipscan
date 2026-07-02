from .database import Database
from .models import SearchResult, SearchRow


class SearchService:
    def __init__(self, db: Database):
        self.db = db

    def search(self, keyword: str, limit: int = 200) -> SearchResult:
        like = f"%{keyword}%"
        archive_rows = self.db.conn.execute(
            """
            SELECT COUNT(*) FROM archives
            WHERE file_name LIKE ? OR file_path LIKE ?
            """,
            (like, like),
        ).fetchone()[0]
        entry_rows = self.db.conn.execute(
            """
            SELECT COUNT(*) FROM archive_entries e
            JOIN archives a ON a.id = e.archive_id
            WHERE e.entry_name LIKE ? OR e.entry_path LIKE ?
            """,
            (like, like),
        ).fetchone()[0]
        total = int(archive_rows) + int(entry_rows)
        rows: list[SearchRow] = []
        for row in self.db.conn.execute(
            """
            SELECT file_name, file_path, file_size, modified_time
            FROM archives
            WHERE file_name LIKE ? OR file_path LIKE ?
            ORDER BY file_path
            LIMIT ?
            """,
            (like, like, limit),
        ).fetchall():
            rows.append(SearchRow("压缩包", row[0], "", row[0], row[1], row[2] or 0, row[3] or 0))
        remaining = max(0, limit - len(rows))
        if remaining:
            for row in self.db.conn.execute(
                """
                SELECT e.entry_name, e.entry_path, e.is_directory, e.size, e.modified_time, a.file_name, a.file_path
                FROM archive_entries e
                JOIN archives a ON a.id = e.archive_id
                WHERE e.entry_name LIKE ? OR e.entry_path LIKE ?
                ORDER BY a.file_path, e.entry_path
                LIMIT ?
                """,
                (like, like, remaining),
            ).fetchall():
                rows.append(
                    SearchRow(
                        "目录" if row[2] else "文件",
                        row[0],
                        row[1],
                        row[5],
                        row[6],
                        row[3] or 0,
                        row[4] or 0,
                    )
                )
        return SearchResult(total, rows)
