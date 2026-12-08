"""独立素材表：素材库基础信息。"""
from __future__ import annotations

from sqlalchemy import Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from models.mixins import TimestampMixin
from core.database import Base


class MaterialRecord(TimestampMixin, Base):
    __tablename__ = "material"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False, server_default=text("''"))
    content: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
    image_url: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("''"))
