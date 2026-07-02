from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont, QIcon, QPainter, QPen, QPixmap


def _render_icon_pixmap(size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    margin = size // 8
    rect = pixmap.rect().adjusted(margin, margin, -margin, -margin)

    # 冷蓝渐变背景（用纯色模拟）
    painter.setBrush(QBrush(QColor("#4a90e2")))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(rect, size // 8, size // 8)

    # 白色 Z 字母
    font = QFont("Microsoft YaHei", size // 2, QFont.Bold)
    painter.setFont(font)
    painter.setPen(QPen(QColor("#ffffff")))
    painter.drawText(pixmap.rect(), Qt.AlignCenter, "Z")

    painter.end()
    return pixmap


def create_app_icon(size: int = 64) -> QIcon:
    return QIcon(_render_icon_pixmap(size))


def save_app_icon_to_ico(output_path: str, sizes: list[int] | None = None) -> Path:
    """生成 ico 文件供 PyInstaller 打包使用，需要 Pillow。"""
    sizes = sizes or [16, 24, 32, 48, 64, 128, 256]
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import tempfile

    from PIL import Image
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])

    images: list[Image.Image] = []
    for size in sizes:
        pixmap = _render_icon_pixmap(size)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            pixmap.save(tmp_path, "PNG")
            img = Image.open(tmp_path).convert("RGBA")
            images.append(img)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    images[0].save(
        output_path,
        format="ICO",
        sizes=[(img.width, img.height) for img in images],
    )
    return output_path
