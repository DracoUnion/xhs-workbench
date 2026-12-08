"""素材相关页面：素材抓取、素材管理。"""
from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout

from widgets import DataTable, Page, fmt_dt


class MaterialScrapePage(Page):
    """素材抓取：当前只做入口占位，避免左侧边栏出现旧功能。"""

    def __init__(self, client, parent=None):
        super().__init__(client, "素材抓取", parent)
        body = QVBoxLayout()
        title = QLabel("素材抓取任务")
        title.setObjectName("cardTitle")
        body.addWidget(title)
        self.table = DataTable(
            [("ID", "id"), ("标题", "title"), ("图片", "image_url"), ("创建时间", "created_at")],
            self,
        )
        body.addWidget(self.table)
        note = QLabel("素材抓取流程尚未接入；当前页面为占位视图。")
        note.setObjectName("muted")
        body.addWidget(note)
        self.root.addLayout(body)
        self.root.addStretch()
        self.refresh()

    def refresh(self) -> None:
        self.table.set_rows([])
        self.set_info("暂无素材抓取任务")


class MaterialManagePage(Page):
    """素材管理：管理 material 表中的素材记录。"""

    def __init__(self, client, parent=None):
        super().__init__(client, "素材管理", parent)
        self.table = DataTable(
            [
                ("ID", "id"),
                ("标题", "title"),
                ("图片", "image_url"),
                ("创建时间", "created_at"),
                ("修改时间", "updated_at"),
            ],
            self,
        )
        self.root.addWidget(self.table)
        self.root.addStretch()
        self.refresh()

    def refresh(self) -> None:
        def fetch():
            rows, _meta = self.client.list_material_records(page=1, page_size=50)
            return rows

        data = self.safe(fetch)
        if data is None:
            return
        self.table.set_rows(
            [
                {
                    "id": m.get("id"),
                    "title": m.get("title") or "—",
                    "image_url": m.get("image_url") or "—",
                    "created_at": fmt_dt(m.get("created_at")),
                    "updated_at": fmt_dt(m.get("updated_at")),
                }
                for m in data
            ]
        )
