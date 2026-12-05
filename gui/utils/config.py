"""Configuration and persistence for the GUI application."""
import json
import os
from pathlib import Path
from typing import Any, Dict

CONFIG_FILENAME = ".gui_config.json"

DEFAULT_CONFIG: Dict[str, Any] = {
    "appearance_mode": "Dark",
    "color_theme": "blue",
    "default_seed": 12345,
    "default_timeout": 30,
    "default_testcases": 15,
    "use_docker": False,
    "last_contest": "",
    "last_problem": "",
    "setup_completed": False,
    "auto_open_folder_on_generate": False,
}


def get_config_path() -> Path:
    """Return the absolute path to .gui_config.json in project root."""
    return Path(__file__).resolve().parent.parent.parent / CONFIG_FILENAME


def load_config() -> Dict[str, Any]:
    """Load configuration from disk, falling back to defaults."""
    config_path = get_config_path()
    if not config_path.exists():
        return dict(DEFAULT_CONFIG)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            config = dict(DEFAULT_CONFIG)
            config.update(data)
            return config
    except Exception:
        return dict(DEFAULT_CONFIG)


def save_config(config: Dict[str, Any]) -> bool:
    """Save configuration to disk."""
    config_path = get_config_path()
    try:
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        return True
    except Exception:
        return False


def update_config_key(key: str, value: Any) -> None:
    """Update a single configuration key."""
    cfg = load_config()
    cfg[key] = value
    save_config(cfg)
