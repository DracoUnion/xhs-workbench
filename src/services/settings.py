"""AppSetting 读写：模型配置（llm.*）等键值配置的入库与读取。"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.platform import AppSetting

# 模型配置在 app_settings 中的 key
LLM_SETTING_KEYS = ("llm.base_url", "llm.api_key", "llm.model_name")


def save_setting(db: Session, key: str, value: Any) -> AppSetting:
    """写入或更新某个 key（value 为 JSON 兼容值）。"""
    s = db.get(AppSetting, key)
    if s is None:
        s = AppSetting(key=key, value=value)
        db.add(s)
    else:
        s.value = value
    db.flush()
    return s


def get_setting(db: Session, key: str, default: Any = None) -> Any:
    s = db.get(AppSetting, key)
    return s.value if s is not None else default


def _get_llm_value(db: Session, key: str) -> str:
    raw = get_setting(db, key, None)
    if raw is None:
        return ""
    # 统一存为 {"value": ...}；兼容直接存字符串的旧数据
    if isinstance(raw, dict):
        return str(raw.get("value", ""))
    return str(raw)


def get_llm_settings(db: Session) -> dict[str, str]:
    """读取三项模型配置，缺失时返回空串。"""
    return {k: _get_llm_value(db, k) for k in LLM_SETTING_KEYS}


def save_llm_settings(db: Session, base_url: str, api_key: str, model_name: str) -> None:
    save_setting(db, "llm.base_url", {"value": base_url})
    save_setting(db, "llm.api_key", {"value": api_key})
    save_setting(db, "llm.model_name", {"value": model_name})
    db.commit()
