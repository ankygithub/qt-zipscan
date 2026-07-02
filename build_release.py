#!/usr/bin/env python
"""Qt-ZipScan 编译打包脚本

用法:
    python build_release.py

流程:
    1. 读取 version.txt 获取版本号
    2. 生成应用图标 ico 文件
    3. 用 PyInstaller --onedir 模式编译为目录形式（启动更快）
    4. 创建 release/v{version}/ 目录
    5. 初始化空数据库 + 默认配置 + logs 目录
    6. 复制整个编译目录（QtZipScan.exe + _internal/ 等依赖）到发布目录
    7. 清理构建产物
"""

import os
import shutil
import subprocess
import sys

# 打包前把项目根目录加入 sys.path，以便导入 gui.icons
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from zipscan.database import Database
from zipscan.paths import DATA_DIR, LOGS_DIR
from gui.icons import save_app_icon_to_ico

VERSION_FILE = os.path.join(PROJECT_ROOT, "version.txt")
RELEASE_BASE = os.path.join(PROJECT_ROOT, "release")
ICON_FILE = os.path.join(PROJECT_ROOT, "assets", "app_icon.ico")


def read_version() -> str:
    """从 version.txt 读取版本号。"""
    if not os.path.exists(VERSION_FILE):
        print(f"[ERROR] 版本文件不存在: {VERSION_FILE}")
        print("请先创建 version.txt，内容格式: VERSION=0.1.0")
        sys.exit(1)
    with open(VERSION_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("VERSION="):
                return line.split("=", 1)[1].strip()
    print("[ERROR] version.txt 中未找到 VERSION= 行")
    sys.exit(1)


def generate_icon() -> str:
    """生成 ico 图标文件。"""
    print("=" * 60)
    print("  [0/3] 生成应用图标 ...")
    print("=" * 60)
    try:
        path = save_app_icon_to_ico(ICON_FILE)
        print(f"  [OK] 图标已生成: {path}")
        return str(path)
    except Exception as exc:
        print(f"[WARNING] 生成 ico 图标失败: {exc}")
        print("[WARNING] 将使用 PyInstaller 默认图标继续打包")
        return ""


def build_exe(icon_path: str) -> str:
    """用 PyInstaller --onedir 模式编译，返回编译输出目录路径。"""
    print("=" * 60)
    print("  [1/3] 编译 exe ...")
    print("=" * 60)

    # 清理旧的构建产物
    for p in ["build", "QtZipScan.spec"]:
        path = os.path.join(PROJECT_ROOT, p)
        if os.path.exists(path):
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)

    dist_path = os.path.join(PROJECT_ROOT, "release", "_build")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onedir",
        "--noconsole",
        "--name", "QtZipScan",
        "--distpath", dist_path,
        "--workpath", os.path.join(PROJECT_ROOT, "build"),
        "--specpath", PROJECT_ROOT,
        "--collect-all", "PySide6",
        "--collect-all", "py7zr",
    ]
    if icon_path and os.path.exists(icon_path):
        cmd.extend(["--icon", icon_path])
    cmd.append(os.path.join(PROJECT_ROOT, "main.py"))

    result = subprocess.run(cmd, cwd=PROJECT_ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        print("[ERROR] PyInstaller 编译失败:")
        print(result.stderr[-2000:])
        sys.exit(1)

    dist_dir = os.path.join(dist_path, "QtZipScan")
    exe_path = os.path.join(dist_dir, "QtZipScan.exe")
    if not os.path.exists(exe_path):
        print("[ERROR] 编译后未找到 QtZipScan.exe")
        sys.exit(1)

    print(f"  [OK] 编译成功: {exe_path}")
    return dist_dir


def init_empty_database(db_path: str) -> None:
    """创建空数据库（仅表结构，无数据）。"""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    db = Database(db_path)
    db.close()
    print(f"  [OK] 空数据库已创建: {db_path}")


def init_default_config(config_path: str) -> None:
    """创建默认的 config.json。"""
    from pathlib import Path

    from zipscan.config import DEFAULT_CONFIG, AppConfig, save_config

    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    config = AppConfig(
        tools=dict(DEFAULT_CONFIG["tools"]),
        ui=dict(DEFAULT_CONFIG["ui"]),
        scanner=dict(DEFAULT_CONFIG["scanner"]),
    )
    save_config(config, Path(config_path))
    print(f"  [OK] 默认配置已创建: {config_path}")


def publish_release(dist_dir: str, version: str) -> str:
    """组织发布目录结构。"""
    import time

    print("=" * 60)
    print(f"  [2/3] 组织 release/v{version} 目录 ...")
    print("=" * 60)

    release_dir = os.path.join(RELEASE_BASE, f"v{version}")
    data_dir = os.path.join(release_dir, "data")
    logs_dir = os.path.join(data_dir, "logs")

    if os.path.exists(release_dir):
        try:
            shutil.rmtree(release_dir)
        except PermissionError:
            # 旧 exe 可能仍被系统锁定，尝试重命名为备份目录
            backup_dir = f"{release_dir}_bak_{int(time.time())}"
            try:
                os.rename(release_dir, backup_dir)
                print(f"  [WARNING] 旧目录被占用，已重命名为: {backup_dir}")
            except PermissionError:
                # 连重命名也被占用，使用新的发布目录
                release_dir = f"{release_dir}_new_{int(time.time())}"
                data_dir = os.path.join(release_dir, "data")
                logs_dir = os.path.join(data_dir, "logs")
                print(f"  [WARNING] 旧目录仍被占用，改用新目录: {release_dir}")

    os.makedirs(release_dir, exist_ok=True)

    # 复制整个编译目录（包含 exe 与 _internal/ 依赖）
    for item in os.listdir(dist_dir):
        src = os.path.join(dist_dir, item)
        dst = os.path.join(release_dir, item)
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    print(f"  [OK] 复制编译目录: {dist_dir} -> {release_dir}")

    os.makedirs(logs_dir, exist_ok=True)
    init_empty_database(os.path.join(data_dir, "zipscan.db"))
    init_default_config(os.path.join(data_dir, "config.json"))

    placeholder = os.path.join(logs_dir, ".gitkeep")
    with open(placeholder, "w") as f:
        f.write("")

    print(f"\n  [OK] 发布目录已就绪:")
    print(f"       {release_dir}")
    print(f"       ├── QtZipScan.exe")
    print(f"       ├── _internal/")
    print(f"       └── data/")
    print(f"           ├── zipscan.db")
    print(f"           ├── config.json")
    print(f"           └── logs/")

    return release_dir


def cleanup() -> None:
    """清理构建中间产物。"""
    print("=" * 60)
    print("  [3/3] 清理构建产物 ...")
    print("=" * 60)

    for p in ["build", os.path.join("release", "_build")]:
        path = os.path.join(PROJECT_ROOT, p)
        if os.path.exists(path):
            shutil.rmtree(path)
            print(f"  [OK] 清理: {p}")

    spec = os.path.join(PROJECT_ROOT, "QtZipScan.spec")
    if os.path.exists(spec):
        os.remove(spec)
        print(f"  [OK] 清理: QtZipScan.spec")

    print("")


def main() -> None:
    version = read_version()
    print(f"\nQt-ZipScan 编译打包脚本 — 版本 {version}\n")

    icon_path = generate_icon()
    dist_dir = build_exe(icon_path)
    publish_release(dist_dir, version)
    cleanup()

    print("=" * 60)
    print(f"  ✅ 打包完成: release/v{version}/")
    print(f"     可直接复制该目录到任何位置运行 QtZipScan.exe")
    print("=" * 60)


if __name__ == "__main__":
    main()
