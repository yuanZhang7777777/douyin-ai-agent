"""Centralized configuration loader with YAML + environment variable overrides."""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG: Dict[str, Any] = {
    "adb": {
        "devices": {
            "phone": {"device_id": "", "label": "Android Phone"},
            "emulator": {"device_id": "127.0.0.1:5555", "label": "Android Emulator"},
        },
        "default": "emulator",
    },
    "uiautomator2": {"init": True, "timeout": 30},
    "glm": {
        "api_key": "",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "vision_model": "glm-4v-flash",
        "text_model": "glm-4-flash",
    },
    "douyin": {
        "package_name": "com.ss.android.ugc.aweme",
        "cache_dir": "/sdcard/Android/data/com.ss.android.ugc.aweme/cache/",
    },
    "humanize": {"min_delay": 1.0, "max_delay": 5.0, "click_variance": 10},
    "agent": {"adapter": "mcp", "mcp_server_port": 8080},
}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(config_path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Load YAML configuration with graceful fallback and env-var overrides.

    Resolution order (highest priority first):
    1. Environment variables (`DOUYIN_AI_API_KEY` / `GLM_API_KEY`, `DOUYIN_AI_BASE_URL`, etc.)
    2. Explicit `config_path` or `config/settings.yaml`
    3. `config/settings.yaml.example`
    4. Built-in `DEFAULT_CONFIG`
    """
    candidates = []
    if config_path is not None:
        candidates.append(Path(config_path))
    else:
        candidates.extend(
            [
                PROJECT_ROOT / "config" / "settings.yaml",
                PROJECT_ROOT / "config" / "settings.yaml.example",
            ]
        )

    loaded: Dict[str, Any] = {}
    for candidate in candidates:
        if candidate.is_file():
            with candidate.open("r", encoding="utf-8") as fh:
                loaded = yaml.safe_load(fh) or {}
            break

    config = _deep_merge(DEFAULT_CONFIG, loaded)

    # Environment overrides keep credentials completely out of source files.
    env_api_key = os.getenv("DOUYIN_AI_API_KEY") or os.getenv("GLM_API_KEY")
    if env_api_key:
        config["glm"]["api_key"] = env_api_key
    elif str(config["glm"].get("api_key", "")).startswith("你的"):
        config["glm"]["api_key"] = ""

    if os.getenv("DOUYIN_AI_BASE_URL"):
        config["glm"]["base_url"] = os.environ["DOUYIN_AI_BASE_URL"]
    if os.getenv("DOUYIN_VISION_MODEL"):
        config["glm"]["vision_model"] = os.environ["DOUYIN_VISION_MODEL"]
    if os.getenv("DOUYIN_TEXT_MODEL"):
        config["glm"]["text_model"] = os.environ["DOUYIN_TEXT_MODEL"]
    if os.getenv("DOUYIN_DEVICE_SERIAL"):
        default_target = config["adb"].get("default", "emulator")
        config["adb"].setdefault("devices", {}).setdefault(default_target, {})[
            "device_id"
        ] = os.environ["DOUYIN_DEVICE_SERIAL"]

    return config
