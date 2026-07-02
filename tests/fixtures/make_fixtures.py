from pathlib import Path
from zipfile import ZipFile


def create_sample_zip(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "w") as zf:
        zf.writestr("docs/合同.pdf", b"contract")
        zf.writestr("docs/合同/验收记录.docx", b"acceptance")
        zf.writestr("src/main.py", b"print('hello')")
        zf.writestr("README.txt", b"readme")
    return path
