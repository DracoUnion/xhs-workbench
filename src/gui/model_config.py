"""模型配置页面：base_url / api_key / 模型名称 三项配置。"""
from __future__ import annotations

from PySide6.QtWidgets import QFormLayout, QLineEdit, QPushButton, QVBoxLayout

from widgets import Page


class ModelConfigPage(Page):
    def __init__(self, client, parent=None):
        super().__init__(client, "模型配置", parent)

        form = QFormLayout()
        self.base_url_edit = QLineEdit()
        self.base_url_edit.setPlaceholderText("请输入 base_url")
        form.addRow("base_url", self.base_url_edit)

        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("请输入 api_key")
        form.addRow("api_key", self.api_key_edit)

        self.model_name_edit = QLineEdit()
        self.model_name_edit.setPlaceholderText("请输入模型名称")
        form.addRow("模型名称", self.model_name_edit)

        self.root.addLayout(form)

        button_row = QVBoxLayout()
        set_btn = QPushButton("设置")
        set_btn.clicked.connect(self._apply)
        button_row.addWidget(set_btn)
        button_row.addStretch()
        self.root.addLayout(button_row)
        self.root.addStretch()

    def _apply(self) -> None:
        self.set_info("模型配置已提交（仅界面占位，待接入后端）")

    def refresh(self) -> None:
        pass
