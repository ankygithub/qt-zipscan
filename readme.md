# Qt-ZipScan — 压缩包索引工具

Qt-ZipScan 是一个 Windows 桌面工具，用于扫描指定目录下的 ZIP / RAR / 7Z 压缩包，读取内部文件清单并建立本地 SQLite 索引。支持图形界面浏览、模糊搜索、HTML 预览报告和 CLI 命令行操作。

## 功能

- **递归扫描** — 选择目录后递归查找压缩包，支持单独添加压缩文件
- **格式支持** — ZIP、RAR（依赖 UnRAR）、7Z
- **本地索引** — 扫描结果保存到 SQLite，可随时回看历史记录
- **模糊搜索** — 按压缩包名、内部文件名、内部目录路径搜索
- **目录树浏览** — 按真实路径分组显示，盘符显示卷标
- **HTML 预览报告** — 生成完整内容的临时 HTML 并用浏览器打开
- **非阻塞界面** — 扫描、搜索、生成报告均在后台线程执行
- **CLI 支持** — 提供与 GUI 等效的命令行命令，便于自动化测试
- **一键打包** — 使用 `build_release.py` 生成独立 exe 发布版

## 快速上手

### 下载发布版

从 [Releases](../../releases) 下载最新版本，解压后直接运行 `QtZipScan.exe`。

首次启动会自动在 `data/` 目录下创建空数据库、默认配置和日志目录。

### 从源码运行

```bash
# 克隆仓库
git clone https://github.com/yourname/qt-zipscan.git
cd qt-zipscan

# 安装依赖
pip install -r requirements.txt

# 运行 GUI
python main.py gui

# 或查看 CLI 命令
python main.py --help
```

### 运行测试

```bash
python -m pytest tests/ -v
```

## 项目结构

```
qt-zipscan/
├── main.py                      # 程序入口
├── version.txt                  # 版本号
├── build_release.py             # 编译打包脚本
├── requirements.txt             # Python 依赖
├── zipscan/                     # 核心服务层
│   ├── archive_parser.py        # ZIP / RAR / 7Z 解析
│   ├── cli.py                   # 命令行接口
│   ├── config.py                # 配置文件管理
│   ├── database.py              # SQLite 数据库层
│   ├── dependencies.py          # UnRAR 等外部依赖检测
│   ├── formatter.py             # 大小/时间格式化
│   ├── logger.py                # 日志管理
│   ├── models.py                # 数据模型
│   ├── paths.py                 # 路径管理
│   ├── report.py                # HTML 预览报告
│   ├── scanner.py               # 扫描服务
│   └── search.py                # 搜索服务
├── gui/                         # Qt GUI 层
│   ├── archive_tree.py          # 左侧目录树
│   ├── icons.py                 # 应用图标
│   ├── main_window.py           # 主窗口
│   ├── scan_worker.py           # 后台任务线程
│   └── table_models.py          # 表格数据模型
├── tests/                       # 测试
├── data/                        # 运行时数据目录
│   ├── zipscan.db               # SQLite 数据库
│   ├── config.json              # 配置文件
│   └── logs/                    # 日志
└── release/                     # 发布版本输出目录
```

## 生成 Release

### 前置条件

- Windows 10+
- Python 3.13+
- PySide6
- rarfile、py7zr
- PyInstaller
- Pillow（用于生成 ico 图标）

### 打包命令

```bash
# 1. 修改版本号（可选）
echo VERSION=0.1.0 > version.txt

# 2. 运行打包脚本
python build_release.py
```

脚本会依次：
1. 读取 `version.txt` 获取版本号
2. 生成 `assets/app_icon.ico` 应用图标
3. 用 PyInstaller `--onedir` 模式编译为目录形式（启动更快，无需每次运行时解压）
4. 创建 `release/v{版本号}/` 目录
5. 初始化空 SQLite 数据库和默认配置
6. 复制整个编译目录（`QtZipScan.exe` + `_internal/` 等依赖）到发布目录
7. 清理构建中间产物

打包完成后，`release/v0.1.0/` 目录可直接复制到任意位置运行 `QtZipScan.exe`。

## 配置文件

首次启动时若 `data/config.json` 不存在，程序会自动创建并尝试检测 UnRAR 路径。

```json
{
  "tools": {
    "unrar_path": "C:\\Program Files (x86)\\WinRAR\\UnRAR.exe",
    "seven_zip_path": ""
  },
  "ui": {
    "table_preview_limit": 200
  },
  "scanner": {
    "max_workers": 4
  }
}
```

若 RAR 扫描不可用，请在 `data/config.json` 中正确配置 `tools.unrar_path`。

## 技术栈

- **Python 3.13** — 开发语言
- **PySide6** — Qt GUI 框架
- **SQLite** — 嵌入式数据库
- **PyInstaller** — 打包为独立 exe
- **pytest** — 测试框架

## License

MIT
