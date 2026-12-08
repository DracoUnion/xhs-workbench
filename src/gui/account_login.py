"""账号登录（多平台 cookie）：小红书 / 微博 / 推特。

每个平台一个可复用面板（_PlatformPanel），主页用 QTabWidget 挂三张。
面板能力：手动输入 cookie、浏览器导入（browser_cookie3 读取对应域）、保存、查看登录态。
"""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QTabWidget, QTextEdit,
    QVBoxLayout, QWidget,
)

from client import ApiError
from theme import ERROR, PRIMARY, SUCCESS
from widgets import DetailBlock, Page, StatCard

# 平台标识 → 展示名 / cookie 必需字段说明
PLATFORM_META = {
    "xhs": {
        "label": "小红书",
        "required_hint": "a1、web_session",
        "placeholder": "粘贴 cookie header 字符串，例如 \"a1=...; web_session=...\"",
        "browser_import": True,
        "domain": ".xiaohongshu.com",
    },
    "weibo": {
        "label": "微博",
        "required_hint": "SUB、_satt、cookie2",
        "placeholder": "粘贴微博 cookie header 字符串",
        "browser_import": True,
        "domain": ".weibo.com",
    },
    "twitter": {
        "label": "推特",
        "required_hint": "auth_token、ct0、guest_id",
        "placeholder": "粘贴推特 cookie header 字符串",
        "browser_import": True,
        "domain": ".x.com",
    },
}


def read_browser_cookies(source: str, domain: str) -> dict[str, str]:
    """按浏览器来源读取指定域的 cookie，返回 {name: value}。

    失败或未安装 browser_cookie3 时返回空 dict。
    """
    import browser_cookie3 as bc3

    if source == "自动":
        names = ("chrome", "edge", "firefox", "brave", "chromium")
    else:
        names = (source.lower(),)

    for name in names:
        loader = getattr(bc3, name, None)
        if not callable(loader):
            continue
        try:
            jar = loader(domain_name=domain)
        except Exception:
            continue
        if not jar:
            continue
        cookies = {c.name: c.value for c in jar}
        if cookies:
            return cookies
    return {}


class _PlatformPanel(QWidget):
    """单个平台的 cookie 配置面板。"""

    def __init__(self, client, platform: str, parent=None):
        super().__init__(parent)
        self.client = client
        self.platform = platform
        meta = PLATFORM_META[platform]

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 顶部：登录态
        top = QHBoxLayout()
        self.status_card = StatCard(f"{meta['label']} 登录态", "未知", PRIMARY)
        top.addWidget(self.status_card)
        hint = QLabel(f"必需字段：{meta['required_hint']}")
        hint.setObjectName("muted")
        top.addWidget(hint)
        top.addStretch()
        layout.addLayout(top)

        # Cookie 输入
        layout.addWidget(self._section("Cookie"))
        self.cookie_edit = QTextEdit()
        self.cookie_edit.setPlaceholderText(meta["placeholder"])
        self.cookie_edit.setFixedHeight(80)
        layout.addWidget(self.cookie_edit)

        # 浏览器导入行（含保存 / 清除）
        browser_row = QHBoxLayout()
        self.browser_combo = QComboBox()
        for name in ("自动", "Chrome", "Edge", "Firefox"):
            self.browser_combo.addItem(name)
        self.browser_import_btn = QPushButton("从浏览器导入")
        self.browser_import_btn.clicked.connect(self._import_from_browser)
        browser_row.addWidget(self.browser_combo)
        browser_row.addWidget(self.browser_import_btn)
        if not meta["browser_import"]:
            note = QLabel("（该平台浏览器导入待接入）")
            note.setObjectName("muted")
            browser_row.addWidget(note)
        browser_row.addStretch()
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self._save)
        clear_btn = QPushButton("清除")
        clear_btn.clicked.connect(self._clear)
        browser_row.addWidget(save_btn)
        browser_row.addWidget(clear_btn)
        layout.addLayout(browser_row)

        # 当前值明细
        layout.addWidget(self._section("当前登录态"))
        self.detail = DetailBlock()
        layout.addWidget(self.detail)

        # 面板级提示行
        self._info_label = QLabel("", self)
        self._info_label.setObjectName("infoLabel")
        self._info_label.hide()
        layout.addWidget(self._info_label)

        self._apply_source_visibility()
        self._last_source = "manual"

    # ---------- 内部 ----------

    def _section(self, title: str) -> QLabel:
        lbl = QLabel(title)
        lbl.setObjectName("cardTitle")
        return lbl

    def _apply_source_visibility(self) -> None:
        """根据平台是否支持浏览器导入，启用/禁用导入控件。"""
        supported = PLATFORM_META[self.platform]["browser_import"]
        self.browser_combo.setEnabled(supported)
        self.browser_import_btn.setEnabled(supported)

    def _import_from_browser(self) -> None:
        meta = PLATFORM_META[self.platform]
        source = self.browser_combo.currentText()
        self._info(f"正在从 {source} 读取 {meta['label']} cookie…")
        try:
            cookies = read_browser_cookies(source, meta["domain"])
        except Exception as exc:
            self._info(f"浏览器导入失败：{exc}", True)
            return
        if not cookies:
            self._info(f"未从 {source} 读取到 {meta['domain']} 的 cookie，请确认已登录并关闭浏览器", True)
            return
        cookie_str = "; ".join(f"{k}={v}" for k, v in cookies.items())
        self.cookie_edit.setPlainText(cookie_str)
        self._last_source = "browser"
        self._info(f"已读取 {len(cookies)} 个 cookie，请校对后点保存")

    def _save(self) -> None:
        cookie = self.cookie_edit.toPlainText().strip()
        if not cookie:
            self._info("请输入或导入 cookie", True)
            return
        result = self.safe(lambda: self.client.save_account_cookies(self.platform, cookie, self._last_source))
        if result is not None:
            self._info("cookie 已保存")
            self.refresh()

    def _clear(self) -> None:
        self.cookie_edit.clear()
        self.refresh()

    def _info(self, text: str, error: bool = False) -> None:
        self._info_label.setText(text)
        self._info_label.setStyleSheet(f"color:{ERROR if error else SUCCESS};")
        self._info_label.show()

    def clear_info(self) -> None:
        self._info_label.hide()

    def safe(self, fn):
        try:
            return fn()
        except ApiError as exc:
            self._info(exc.message, True)
            return None
        except Exception as exc:
            self._info(str(exc), True)
            return None

    # ---------- 对外 ----------

    def refresh(self) -> None:
        status = self.safe(lambda: self.client.get_account_status(self.platform))
        if status is None:
            return
        self._render(status)

    def _render(self, status: dict) -> None:
        ok = bool(status.get("authenticated"))
        self.status_card.set_value("已登录" if ok else "未登录")
        self.status_card.value.setStyleSheet(f"color:{SUCCESS if ok else ERROR};")
        if ok and status.get("cookies"):
            cookie_str = "; ".join(f"{k}={v}" for k, v in status["cookies"].items())
            self.cookie_edit.setPlainText(cookie_str)
        else:
            self.cookie_edit.clear()
        self.detail.clear()
        self.detail.add("认证状态", "已登录" if ok else "未登录")
        self.detail.add("已就绪字段", ", ".join(status.get("present", [])) or "（无）")
        self.detail.add("来源", status.get("source") or "—")
        self.detail.add("更新时间", status.get("updated_at") or "—")


class AccountLoginPage(Page):
    """账号登录：三平台 cookie 管理，Tab 切换。"""

    def __init__(self, client, parent=None):
        super().__init__(client, "账号登录", parent)

        self.tabs = QTabWidget()
        self.panels: dict[str, _PlatformPanel] = {}
        for platform, meta in PLATFORM_META.items():
            panel = _PlatformPanel(client, platform, self)
            self.panels[platform] = panel
            self.tabs.addTab(panel, meta["label"])
        self.root.addWidget(self.tabs, 1)

        self.refresh()

    def refresh(self) -> None:
        for panel in self.panels.values():
            panel.refresh()
