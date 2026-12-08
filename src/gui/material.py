"""素材相关页面：素材抓取、素材管理。"""
from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout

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

        page_label = QLabel("页数")
        page_label.setObjectName("fieldLabel")
        toolbar.addWidget(page_label)
        self.page_spin = QSpinBox()
        self.page_spin.setRange(1, 100)
        self.page_spin.setValue(1)
        toolbar.addWidget(self.page_spin)

        size_label = QLabel("每页大小")
        size_label.setObjectName("fieldLabel")
        toolbar.addWidget(size_label)
        self.page_size_spin = QSpinBox()
        self.page_size_spin.setRange(10, 100)
        self.page_size_spin.setValue(20)
        toolbar.addWidget(self.page_size_spin)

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

        self._notes: list[dict] = []

        self.refresh()

    def _search(self) -> None:
        keyword = self.keyword_input.text().strip()
        if not keyword:
            self.set_info("请输入关键词", True)
            return
        page = self.page_spin.value()
        page_size = self.page_size_spin.value()
        self.set_info(f"正在搜索：{keyword}（第 {page} 页，每页 {page_size} 条）…")
        self._notes = self.safe(
            lambda: self.client.search_material_notes(keyword, page=page, page_size=page_size)
        ) or []
        self._render_notes()

    def _render_notes(self) -> None:
        self.table.set_rows(
            [
                {
                    "id": n.get("note_id") or n.get("noteId") or "—",
                    "title": n.get("title") or "—",
                    "content": (n.get("body") or n.get("desc") or "")[:120],
                }
                for n in self._notes
            ]
        )
        self.set_info(f"命中 {len(self._notes)} 条笔记")

    def refresh(self) -> None:
        self._render_notes()
        if not self._notes:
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
