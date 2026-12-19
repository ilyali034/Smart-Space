from __future__ import annotations

from PySide6.QtCore import QThreadPool, QTimer
from PySide6.QtWidgets import QGridLayout, QLabel, QVBoxLayout, QWidget

from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.core.tasks import Task
from smart_space_desktop.ui.widgets import Card


class DashboardPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        grid = QGridLayout()
        grid.setSpacing(14)
        self.cards: dict[str, QLabel] = {}
        for index, key in enumerate(("total", "online", "offline", "unknown")):
            card = Card()
            title = QLabel(key.upper())
            title.setObjectName("Muted")
            value = QLabel("—")
            value.setObjectName("CardTitle")
            card.body.addWidget(title)
            card.body.addWidget(value)
            self.cards[key] = value
            grid.addWidget(card, 0, index)
        outer.addLayout(grid)
        self.message = QLabel("")
        self.message.setObjectName("Small")
        self.message.setWordWrap(True)
        outer.addWidget(self.message)
        outer.addStretch(1)
        ctx.refresh_requested.connect(self.refresh)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)
        self.refresh()
        if not self.ctx.settings.demo_mode:
            self.timer.start(self.ctx.settings.poll_seconds * 1000)

    def hideEvent(self, event: object) -> None:
        self.timer.stop()
        super().hideEvent(event)

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — backend values are not displayed.")
            return
        task = Task(lambda: self.ctx.client().get(f"{API_PREFIX}/devices", params={"limit": 500}))
        task.signals.done.connect(self._render)
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot load devices: {exc}"))
        QThreadPool.globalInstance().start(task)

    def _render(self, devices: list[dict[str, object]]) -> None:
        counts = {"total": len(devices), "online": 0, "offline": 0, "unknown": 0}
        for device in devices:
            availability = str(device.get("availability", "unknown"))
            counts[availability if availability in counts else "unknown"] += 1
        for key, value in counts.items():
            self.cards[key].setText(str(value))
        self.message.setText("Live counts from GET /api/v1/devices")
