from __future__ import annotations

import uuid

from PySide6.QtCore import QThreadPool, Qt, QTimer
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


class DevicesPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        self.devices: list[dict[str, object]] = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search devices")
        self.search.textChanged.connect(self._filter)
        top.addWidget(self.search, 1)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh)
        top.addWidget(refresh)
        outer.addLayout(top)
        self.message = QLabel("")
        self.message.setObjectName("Small")
        outer.addWidget(self.message)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Name", "Type", "Availability", "State", "Commands"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        outer.addWidget(self.table, 1)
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
            self.message.setText("Demo Mode — no backend devices are loaded.")
            self._render([])
            return
        task = Task(lambda: self.ctx.client().get(f"{API_PREFIX}/devices", params={"limit": 500}))
        task.signals.done.connect(self._render)
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot load devices: {exc}"))
        QThreadPool.globalInstance().start(task)

    def _filter(self) -> None:
        query = self.search.text().strip().lower()
        visible = [d for d in self.devices if query in str(d.get("name", "")).lower() or query in str(d.get("slug", "")).lower()]
        self._render(visible)

    def _render(self, devices: list[dict[str, object]]) -> None:
        self.devices = devices
        self.table.setRowCount(0)
        for row, device in enumerate(devices):
            self.table.insertRow(row)
            values = [str(device.get("name", "")), str(device.get("type", "")), str(device.get("availability", "")), str(device.get("state", {}))]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, col, item)
            buttons = QWidget()
            layout = QHBoxLayout(buttons)
            layout.setContentsMargins(4, 2, 4, 2)
            capabilities = set(str(v) for v in device.get("capabilities", []) or [])
            if "on_off" in capabilities:
                on = QPushButton("On")
                on.setObjectName("Primary")
                on.clicked.connect(lambda _=False, d=device: self._submit(d, "turn_on", {}))
                off = QPushButton("Off")
                off.setObjectName("Secondary")
                off.clicked.connect(lambda _=False, d=device: self._submit(d, "turn_off", {}))
                layout.addWidget(on)
                layout.addWidget(off)
            if "brightness" in capabilities:
                bright = QPushButton("50%")
                bright.setObjectName("Secondary")
                bright.clicked.connect(lambda _=False, d=device: self._submit(d, "set_brightness", {"brightness": 50}))
                layout.addWidget(bright)
            layout.addStretch(1)
            self.table.setCellWidget(row, 4, buttons)
        self.message.setText(f"Loaded {len(devices)} devices")

    def _submit(self, device: dict[str, object], action: str, parameters: dict[str, object]) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — command not sent.")
            return
        slug = str(device.get("slug", ""))

        def submit() -> dict[str, object]:
            return self.ctx.client().post(
                f"{API_PREFIX}/devices/{slug}/command",
                json_body={"command_id": str(uuid.uuid4()), "action": action, "parameters": parameters, "source": "api"},
            )

        task = Task(submit)
        task.signals.done.connect(lambda command: self._submitted(command))
        task.signals.failed.connect(lambda exc: self.message.setText(f"Command failed: {exc}"))
        QThreadPool.globalInstance().start(task)

    def _submitted(self, command: dict[str, object]) -> None:
        self.ctx.remember_command(command)
        self.message.setText(f"Command: {command.get('status')} — {command.get('decision_reasons', [])}")
