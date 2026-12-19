from __future__ import annotations

from PySide6.QtCore import QThreadPool, Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.core.tasks import Task


class ActivityPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        top = QHBoxLayout()
        self.kind = QLineEdit()
        self.kind.setPlaceholderText("Filter kind: device, room, command...")
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh)
        top.addWidget(self.kind, 1)
        top.addWidget(refresh)
        outer.addLayout(top)

        self.message = QLabel("")
        self.message.setObjectName("Small")
        outer.addWidget(self.message)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Time", "Kind", "Action", "Summary", "Target"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        outer.addWidget(self.table, 1)

        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — no backend activities are loaded.")
            self._render([])
            return

        kind = self.kind.text().strip() or None
        params = {"limit": 500}
        if kind:
            params["kind"] = kind

        task = Task(lambda: self.ctx.client().get(f"{API_PREFIX}/activities", params=params))
        task.signals.done.connect(self._render)
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot load activities: {exc}"))
        QThreadPool.globalInstance().start(task)

    def _render(self, activities: list[dict[str, object]]) -> None:
        self.table.setRowCount(0)
        for row, item in enumerate(activities):
            values = [
                str(item.get("occurred_at", "")),
                str(item.get("kind", "")),
                str(item.get("action", "")),
                str(item.get("summary", "")),
                str(item.get("target", "")),
            ]
            self.table.insertRow(row)
            for col, value in enumerate(values):
                table_item = QTableWidgetItem(value)
                table_item.setFlags(table_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, col, table_item)
        self.message.setText(f"Loaded {len(activities)} activities")
