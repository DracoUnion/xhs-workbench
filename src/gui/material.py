"""素材相关页面：素材抓取、素材管理。"""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout,
)

from services.material import add_notes_to_library, search_notes_with_detail
from widgets import DataTable, Page, fmt_dt


class _MaterialSearchWorker(QThread):
    """后台线程：搜索 + 逐条拉详情补正文，避免阻塞 UI。直接调 service 层。"""

    progress = Signal(int, int)      # done, total
    finished_notes = Signal(list)
    failed = Signal(str)

    def __init__(self, keyword: str, page: int, page_size: int, parent=None):
        super().__init__(parent)
        self.keyword = keyword
        self.page = page
        self.page_size = page_size

    def run(self) -> None:  # pragma: no cover - Qt 线程
        try:
            notes = search_notes_with_detail(
                self.keyword,
                page=self.page,
                page_size=self.page_size,
                on_progress=self.progress.emit,
            )
            self.finished_notes.emit(notes)
        except Exception as exc:
            self.failed.emit(str(exc))


class MaterialScrapePage(Page):
    """素材抓取：搜索 + 逐条拉详情补正文，结果缓存并展示在表格中。"""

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
        self._search_btn = search_btn

        self.root.addLayout(toolbar)

        self.table = DataTable(
            [("加入", "check"), ("ID", "id"), ("标题", "title"), ("内容", "content")],
            self,
        )
        self.table.set_check_column(0)
        self.root.addWidget(self.table)
        self.root.addStretch()

        self._notes: list[dict] = []
        self._worker: _MaterialSearchWorker | None = None
        self._searching = False

        add_btn = QPushButton("加入素材库")
        add_btn.clicked.connect(self._add_to_library)
        add_btn.setEnabled(False)
        self._add_btn = add_btn
        add_label_row = QHBoxLayout()
        add_label_row.addWidget(add_btn)
        add_label_row.addStretch()
        self.root.addLayout(add_label_row)

        self.table.check_changed.connect(self._on_check_changed)

        self.refresh()

    def _search(self) -> None:
        if self._searching:
            return
        keyword = self.keyword_input.text().strip()
        if not keyword:
            self.set_info("请输入关键词", True)
            return
        page = self.page_spin.value()
        page_size = self.page_size_spin.value()
        self._searching = True
        self._search_btn.setEnabled(False)
        self.set_info(f"正在搜索并抓取正文：{keyword}（第 {page} 页，每页 {page_size} 条）…")

        self._worker = _MaterialSearchWorker(keyword, page, page_size, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_notes.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, done: int, total: int) -> None:
        self.set_info(f"正在抓取正文 {done}/{total}…")

    def _on_finished(self, notes: list) -> None:
        self._notes = notes
        self._searching = False
        self._search_btn.setEnabled(True)
        self._render_notes()

    def _on_failed(self, message: str) -> None:
        self._searching = False
        self._search_btn.setEnabled(True)
        self.set_info(message, True)

    def _on_check_changed(self, row: int, checked: bool) -> None:
        self._sync_add_btn()

    def _sync_add_btn(self) -> None:
        idxs = self.table.selected_check_indices()
        self._add_btn.setEnabled(len(idxs) > 0)
        self._add_btn.setText(f"加入素材库 ({len(idxs)})" if idxs else "加入素材库")

    def _render_notes(self) -> None:
        self.table.set_rows(
            [
                {
                    "check": False,
                    "id": n.get("note_id") or "—",
                    "title": n.get("title") or "—",
                    "content": (n.get("body") or "")[:120] or "—",
                    "_note": n,
                }
                for n in self._notes
            ]
        )
        self._sync_add_btn()
        self.set_info(f"命中 {len(self._notes)} 条笔记")

    def _add_to_library(self) -> None:
        idxs = self.table.selected_check_indices()
        if not idxs:
            self.set_info("请先勾选要加入的笔记", True)
            return
        rows = self.table.model_obj.rows
        selected_notes = [rows[i]["_note"] for i in idxs]
        try:
            result = add_notes_to_library(selected_notes)
        except Exception as exc:
            self.set_info(f"加入素材库失败：{exc}", True)
            return
        self.set_info(
            f"成功加入 {result['added']} 条，跳过 {result['skipped']} 条已存在"
        )
        # 清空勾选
        for i in idxs:
            rows[i]["check"] = False
        self.table.model_obj.layoutChanged.emit()
        self._sync_add_btn()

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
