"""模型配置页面：base_url / api_key / 模型名称 三项配置。"""
from __future__ import annotations

from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout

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

        button_row = QHBoxLayout()
        env_btn = QPushButton("从环境变量中读取配置")
        env_btn.clicked.connect(self._load_from_env)
        button_row.addWidget(env_btn)
        button_row.addStretch()
        set_btn = QPushButton("设置")
        set_btn.clicked.connect(self._apply)
        button_row.addWidget(set_btn)
        self.root.addLayout(button_row)
        self.root.addStretch()

    def _load_from_env(self) -> None:
        import os
        self.base_url_edit.setText(os.environ.get("OPENAI_BASE_URL", os.environ.get("BASE_URL", "")))
        self.api_key_edit.setText(os.environ.get("OPENAI_API_KEY", os.environ.get("API_KEY", "")))
        self.model_name_edit.setText(os.environ.get("OPENAI_MODEL", os.environ.get("MODEL_NAME", "")))
        self.set_info("已从环境变量读取配置")

    def _apply(self) -> None:
        base_url = self.base_url_edit.text().strip()
        api_key = self.api_key_edit.text().strip()
        model_name = self.model_name_edit.text().strip()
        if not base_url or not api_key or not model_name:
            missing = []
            if not base_url:
                missing.append("base_url")
            if not api_key:
                missing.append("api_key")
            if not model_name:
                missing.append("模型名称")
            self.set_info("以下项不能为空：" + "、".join(missing), True)
            return
        result = self.safe(lambda: self.client.save_model_config(base_url, api_key, model_name))
        if result is not None:
            self.set_info("模型配置已保存")
            self.refresh()

    def refresh(self) -> None:
        data = self.safe(self.client.get_model_config)
        if data is None:
            return
        self.base_url_edit.setText(data.get("llm.base_url", ""))
        self.api_key_edit.setText(data.get("llm.api_key", ""))
        self.model_name_edit.setText(data.get("llm.model_name", ""))
