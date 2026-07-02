import shutil
from pathlib import Path


COMMON_UNRAR_PATHS = [
    Path(r"C:\Program Files\WinRAR\UnRAR.exe"),
    Path(r"C:\Program Files (x86)\WinRAR\UnRAR.exe"),
]


def _registry_unrar_candidates() -> list[Path]:
    try:
        import winreg
    except ImportError:
        return []

    keys = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\WinRAR.exe",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\WinRAR.exe",
    ]
    candidates: list[Path] = []
    for key_name in keys:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_name) as key:
                value, _ = winreg.QueryValueEx(key, None)
                winrar_path = Path(value)
                candidates.append(winrar_path.parent / "UnRAR.exe")
        except OSError:
            continue
    return candidates


def find_existing_unrar_path(
    configured_path: str = "",
    common_paths: list[Path] | None = None,
    search_path: bool = True,
    search_registry: bool = True,
) -> Path | None:
    candidates: list[Path] = []
    if configured_path:
        candidates.append(Path(configured_path))
    if search_path:
        for name in ("UnRAR.exe", "unrar"):
            found = shutil.which(name)
            if found:
                candidates.append(Path(found))
    if search_registry:
        candidates.extend(_registry_unrar_candidates())
    candidates.extend(common_paths if common_paths is not None else COMMON_UNRAR_PATHS)
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate
    return None
