"""多平台账号 cookie 存储：小红书 / 微博 / 推特，一平台一行。"""
from __future__ import annotations

from sqlalchemy import JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from models.mixins import TimestampMixin
from core.database import Base

# 支持的平台标识
PLATFORMS = ("xhs", "weibo", "twitter")


class PlatformAccount(TimestampMixin, Base):
    __tablename__ = "platform_accounts"

    platform: Mapped[str] = mapped_column(String(16), primary_key=True)
    cookies: Mapped[dict] = mapped_column(JSON, nullable=False, server_default="{}")
    source: Mapped[str] = mapped_column(String(16), nullable=False, server_default="")
    cookie_file: Mapped[str | None] = mapped_column(Text, server_default="")
