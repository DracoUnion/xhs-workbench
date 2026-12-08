"""素材相关页面：素材抓取、素材管理。"""
from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from widgets import DataTable, Page, fmt_dt


class MaterialScrapePage(Page):
    """素材抓取：按来源 + 关键词检索素材，结果展示在表格中。"""

    def __init__(self, client, parent=None):
        super().__init__(client, "素材抓取", parent)

        toolbar = QHBoxLayout()
        source_label = QLabel("来源")
        source_label.setObjectName("fieldLabel")
        toolbar.addWidget(source_label)
        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(160)
        toolbar.addWidget(self.source_combo)

        keyword_label = QLabel("关键词")
        keyword_label.setObjectName("fieldLabel")
        toolbar.addWidget(keyword_label)
        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("请输入关键词")
        toolbar.addWidget(self.keyword_input, 1)

        search_btn = QPushButton("搜索")
        search_btn.clicked.connect(self._search)
        toolbar.addWidget(search_btn)

        self.root.addLayout(toolbar)

        self.table = DataTable(
            [("ID", "id"), ("标题", "title"), ("内容", "content")],
            self,
        )
        self.root.addWidget(self.table)
        self.root.addStretch()

        self.refresh()

    def _search(self) -> None:
        keyword = self.keyword_input.text().strip()
        source = self.source_combo.currentText().strip()
        self.table.set_rows([])
        self.set_info(f"搜索：来源={source or '全部'}，关键词={keyword or '（空）'}")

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
