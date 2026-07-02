from html import escape


def format_size(size: int) -> str:
    value = float(size or 0)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(value) < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


def html_escape(value: object) -> str:
    return escape(str(value), quote=True)
