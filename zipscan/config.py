import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .paths import CONFIG_PATH, ensure_data_dirs


@dataclass(frozen=True)
class AppConfig:
    tools: dict[str, str]
    ui: dict[str, int]
    scanner: dict[str, int]


DEFAULT_CONFIG = {
    "tools": {
        "unrar_path": "",
        "seven_zip_path": "",
    },
    "ui": {
        "table_preview_limit": 200,
    },
    "scanner": {
        "max_workers": 4,
    },
}


def _merge_defaults(raw: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    for section, values in raw.items():
        if isinstance(values, dict) and isinstance(merged.get(section), dict):
            merged[section].update(values)
        else:
            merged[section] = values
    return merged


def load_or_create_config(config_path: Path = CONFIG_PATH) -> AppConfig:
    ensure_data_dirs()
    if config_path.exists():
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        data = _merge_defaults(raw)
    else:
        data = json.loads(json.dumps(DEFAULT_CONFIG))
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return AppConfig(
        tools=dict(data["tools"]),
        ui=dict(data["ui"]),
        scanner=dict(data["scanner"]),
    )


def save_config(config: AppConfig, config_path: Path = CONFIG_PATH) -> None:
    config_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "tools": config.tools,
        "ui": config.ui,
        "scanner": config.scanner,
    }
    config_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
