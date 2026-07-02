import ctypes
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem


def _get_volume_label(drive: str) -> str:
    try:
        root = f"{drive}\\" if ":" in drive else drive
        buf = ctypes.create_unicode_buffer(261)
        ctypes.windll.kernel32.GetVolumeInformationW(
            ctypes.c_wchar_p(root),
            buf,
            ctypes.sizeof(buf),
            None,
            None,
            None,
            None,
            0,
        )
        return buf.value
    except Exception:
        return ""


def _drive_display(drive: str) -> str:
    label = _get_volume_label(drive)
    if label:
        return f"[{label}] {drive.upper()}"
    return drive.upper()


def populate_archive_tree(tree: QTreeWidget, archive_rows) -> None:
    tree.clear()
    roots: dict[str, QTreeWidgetItem] = {}
    dirs: dict[str, QTreeWidgetItem] = {}
    for row in archive_rows:
        file_path = Path(row["file_path"])
        drive = file_path.drive or "本地"
        root = roots.get(drive)
        if root is None:
            root = QTreeWidgetItem([_drive_display(drive)])
            root.setData(0, Qt.UserRole, drive)
            roots[drive] = root
            tree.addTopLevelItem(root)
        parent = root
        current = drive
        for part in file_path.parent.parts[1:]:
            current = str(Path(current) / part)
            item = dirs.get(current)
            if item is None:
                item = QTreeWidgetItem([part])
                dirs[current] = item
                parent.addChild(item)
            parent = item
        archive_item = QTreeWidgetItem([file_path.name])
        archive_item.setData(0, Qt.UserRole, str(file_path))
        if row["scan_status"] == "failed":
            archive_item.setText(0, f"{file_path.name}  失败")
        parent.addChild(archive_item)
    for index in range(tree.topLevelItemCount()):
        tree.topLevelItem(index).setExpanded(True)
