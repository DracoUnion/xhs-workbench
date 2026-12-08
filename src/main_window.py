"""主窗口：侧边导航 + 顶栏 + 页面堆栈。对齐 frontend/src/layouts/MainLayout.tsx。"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow,
    QStackedWidget, QVBoxLayout, QWidget,
)

from client import get_client
from gui.dashboard import DashboardPage
from gui.account_login import AccountLoginPage
from gui.material import MaterialManagePage, MaterialScrapePage
from gui.model_config import ModelConfigPage
from ws_client import TaskEventClient

# (导航项文本, 路由 key)
NAV_ITEMS: list[tuple[str, str]] = [
    ("首页", "dashboard"),
    ("素材抓取", "material_scrape"),
    ("素材管理", "material_manage"),
    ("账号登录", "account_login"),
    ("模型配置", "model_config"),
]


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("自媒体 AI 工作台")
        self.resize(1280, 820)
        self.client = get_client()

        self._body = QWidget()
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 0, 0, 0)
        self._body_layout.setSpacing(0)
        self.setCentralWidget(self._body)

        # 进程内事件桥
        self.ws = TaskEventClient(self.client.auth)
        self.ws.event_ready.connect(self._on_ws_event)
        self.ws.connected.connect(self._on_ws_connected)
        self.ws.start()

        # 启动直接进入主界面（登录态由 main.py 在启动时建立）
        self._build_app()
        self._body_layout.addWidget(self._app_widget)
        self._app_widget.show()
        self.ws.connected.emit(True)

    # ---------- 主界面 ----------

    def _build_app(self) -> None:
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 侧边导航
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 12, 0, 12)
        logo = QLabel("自媒体 AI 工作台")
        logo.setObjectName("logo")
        side.addWidget(logo)

        self.nav = QListWidget()
        self.nav.setObjectName("navList")
        for text, key in NAV_ITEMS:
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, key)
            self.nav.addItem(item)
        self.nav.currentItemChanged.connect(self._on_nav)
        side.addWidget(self.nav, 1)
        layout.addWidget(sidebar, 1)

        # 右侧内容区
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(24, 8, 24, 8)
        self.ws_badge = QLabel("● 实时连接中")
        self.ws_badge.setObjectName("wsBadge")
        header.addWidget(self.ws_badge)
        header.addStretch()
        user_box = QHBoxLayout()
        self.user_label = QLabel()
        self.user_label.setObjectName("userLabel")
        user_box.addWidget(self.user_label)
        header.addLayout(user_box)
        header_frame = QFrame()
        header_frame.setObjectName("headerBar")
        header_frame.setLayout(header)
        right.addWidget(header_frame)

        self.stack = QStackedWidget()
        pages: dict[str, QWidget] = {}

        # —— 顶层页面 ——
        dashboard = DashboardPage(self.client)
        pages["dashboard"] = dashboard

        material_scrape = MaterialScrapePage(self.client)
        pages["material_scrape"] = material_scrape

        material_manage = MaterialManagePage(self.client)
        pages["material_manage"] = material_manage

        account_login = AccountLoginPage(self.client)
        pages["account_login"] = account_login

        model_config = ModelConfigPage(self.client)
        pages["model_config"] = model_config

        for key, page in pages.items():
            self.stack.addWidget(page)
            page.setObjectName(key)

        right.addWidget(self.stack, 1)
        layout.addLayout(right, 5)

        self.pages = pages
        self._app_widget = widget
        self._current_route: str | None = None

        self.user_label.setText(self.client.auth.username or "")
        self._nav_to("dashboard")

    def _nav_to(self, key: str) -> None:
        self._current_route = key
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        page.refresh()

    def _on_nav(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return
        self._nav_to(current.data(Qt.UserRole))

    # ---------- WS ----------

    def _on_ws_event(self, event: dict) -> None:
        # Dashboard 近期任务随事件刷新（对齐 react-query version 失效）
        if self._current_route == "dashboard":
            self.pages["dashboard"].refresh()

    def _on_ws_connected(self, ok: bool) -> None:
        if ok:
            self.ws_badge.setText("● 实时连接中")
        else:
            self.ws_badge.setText("○ 未连接")

    # ---------- 关闭 ----------

    def closeEvent(self, event) -> None:  # noqa: N802
        self.ws.stop()
        self.ws.wait(3000)
        super().closeEvent(event)
