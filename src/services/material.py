"""素材库（material 表）服务：把抓取到的笔记加入素材库。

提供自管理 Session 的函数，供 GUI 直接调用（不经 client 层）。
"""
from __future__ import annotations

from typing import Any

from core.database import SessionLocal
from models.material import MaterialRecord
from models.platform_account import PlatformAccount


def get_xhs_cookies() -> dict[str, str]:
    """从 platform_accounts 读小红书 cookie。"""
    db = SessionLocal()
    try:
        row = db.get(PlatformAccount, "xhs")
        return (row.cookies or {}) if row else {}
    finally:
        db.close()


def search_notes_with_detail(
    keyword: str,
    page: int = 1,
    page_size: int = 20,
    on_progress=None,
) -> list[dict[str, Any]]:
    """用账号表里的小红书 cookie 搜索 + 逐条拉详情补正文。

    慢操作，务必在工作线程调用。返回归一后的笔记列表（含 body）。
    """
    from adapters.xhs.bridge import XhsGateway

    cookies = get_xhs_cookies()
    if not cookies:
        raise RuntimeError("请先在账号登录页保存小红书 cookie")
    gateway = XhsGateway(cookies=cookies)
    return gateway.search_notes_with_detail(
        keyword, page=page, page_size=page_size, on_progress=on_progress
    )


def add_notes_to_library(notes: list[dict[str, Any]]) -> dict[str, int]:
    """把若干笔记 upsert 进 material 表，按 note_id 去重。

    每条 note 结构（来自 normalize_note）：
      note_id / title / body / images[{url,seq}]
    返回 {"added": N, "skipped": M}。
    """
    added = 0
    skipped = 0
    db = SessionLocal()
    try:
        for note in notes:
            note_id = str(note.get("note_id") or "").strip()
            # 已有同 note_id 则跳过（material 表按 title+image_url 兜底去重）
            if note_id:
                exists = db.query(MaterialRecord).filter(
                    MaterialRecord.title == _title_of(note),
                    MaterialRecord.image_url == _image_url_of(note),
                ).first()
                if exists:
                    skipped += 1
                    continue
            db.add(MaterialRecord(
                title=_title_of(note),
                content=(note.get("body") or ""),
                image_url=_image_url_of(note),
            ))
            added += 1
        db.commit()
    finally:
        db.close()
    return {"added": added, "skipped": skipped}


def _title_of(note: dict[str, Any]) -> str:
    title = (note.get("title") or "").strip()
    if title:
        return title[:255]
    # 空标题时用正文前 30 字兜底
    return (note.get("body") or "")[:30]


def _image_url_of(note: dict[str, Any]) -> str:
    images = note.get("images") or []
    for img in images:
        url = (img.get("url") if isinstance(img, dict) else str(img)).strip()
        if url:
            return url
    return ""
