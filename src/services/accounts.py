"""多平台账号 cookie 服务：读 / 写 / 状态，一平台一行（platform_accounts）。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from models.platform_account import PLATFORMS, PlatformAccount


def _dt(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def _cookie_str_to_dict(cookie: str) -> dict[str, str]:
    """header 字符串 → dict。'a1=x; web_session=y' → {'a1':'x','web_session':'y'}。"""
    out: dict[str, str] = {}
    for part in cookie.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def save_account_cookies(db: Session, platform: str, cookies: str, source: str = "manual") -> dict[str, Any]:
    """保存某平台 cookie。cookies 为 header 字符串，解析后入库。"""
    if platform not in PLATFORMS:
        raise ValueError(f"不支持的平台: {platform!r}，可选 {PLATFORMS}")
    cookie_dict = _cookie_str_to_dict(cookies)
    row = db.get(PlatformAccount, platform)
    if row is None:
        row = PlatformAccount(platform=platform)
        db.add(row)
    row.cookies = cookie_dict
    row.source = source
    db.flush()
    db.commit()
    return get_account_status(db, platform)


def get_account_status(db: Session, platform: str) -> dict[str, Any]:
    """返回该平台登录态摘要，形状对齐小红书 cookie_status。"""
    if platform not in PLATFORMS:
        raise ValueError(f"不支持的平台: {platform!r}，可选 {PLATFORMS}")
    row = db.get(PlatformAccount, platform)
    if row is None:
        return {
            "authenticated": False,
            "cookies": {},
            "present": [],
            "source": None,
            "cookie_file": None,
            "updated_at": None,
        }
    cookies: dict[str, str] = row.cookies or {}
    return {
        "authenticated": bool(cookies),
        "cookies": cookies,
        "present": sorted(cookies.keys()),
        "source": row.source,
        "cookie_file": row.cookie_file,
        "updated_at": _dt(row.updated_at),
    }


def list_platform_accounts(db: Session) -> dict:
    """列出所有平台的登录态摘要。"""
    return {p: get_account_status(db, p) for p in PLATFORMS}
