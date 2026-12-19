from __future__ import annotations

from PySide6.QtCore import QThreadPool, Qt
from PySide6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.core.tasks import Task


class CommandsPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        top = QHBoxLayout()
        top.addStretch(1)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh)
        top.addWidget(refresh)
        outer.addLayout(top)
        self.message = QLabel("Only commands known in this desktop session are shown. The backend has no command-history endpoint.")
        self.message.setObjectName("Small")
        self.message.setWordWrap(True)
        outer.addWidget(self.message)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Action", "Status", "Reasons", "Expires", "Acknowledged", "Actions"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        outer.addWidget(self.table, 1)
        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self._render([])
            self.message.setText("Demo Mode — no backend commands are loaded.")
            return
        ids = [str(c.get("command_id")) for c in self.ctx.command_list() if c.get("command_id")]
        if not ids:
            self._render([])
            return

        def load() -> list[dict[str, object]]:
            client = self.ctx.client()
            return [client.get(f"{API_PREFIX}/commands/{cid}") for cid in ids]

        task = Task(load)
        task.signals.done.connect(self._render)
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot refresh commands: {exc}"))
        QThreadPool.globalInstance().start(task)

    def _render(self, commands: list[dict[str, object]]) -> None:
        for command in commands:
            self.ctx.remember_command(command)
        commands = self.ctx.command_list()
        self.table.setRowCount(0)
        for row, command in enumerate(commands):
            self.table.insertRow(row)
            values = [str(command.get("action", "")), str(command.get("status", "")), ", ".join(command.get("decision_reasons", []) or []), str(command.get("expires_at") or ""), str(command.get("acked_at") or "")]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, col, item)
            status = str(command.get("status", ""))
            widget = QWidget()
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(4, 2, 4, 2)
            if status == "awaiting_confirmation":
                confirm = QPushButton("Confirm")
                confirm.setObjectName("Primary")
                confirm.clicked.connect(lambda _=False, c=command: self._confirm(c, True))
                reject = QPushButton("Reject")
                reject.setObjectName("Secondary")
                reject.clicked.connect(lambda _=False, c=command: self._confirm(c, False))
                layout.addWidget(confirm)
                layout.addWidget(reject)
            layout.addStretch(1)
            self.table.setCellWidget(row, 5, widget)

    def _confirm(self, command: dict[str, object], confirm: bool) -> None:
        cid = str(command.get("command_id", ""))
        action = "confirm" if confirm else "reject"

        def submit() -> dict[str, object]:
            return self.ctx.client().post(f"{API_PREFIX}/commands/{cid}/{action}")

        task = Task(submit)
        task.signals.done.connect(lambda result: (self.ctx.remember_command(result), self.refresh(), self.message.setText(f"Command is now {result.get('status')}")))
        task.signals.failed.connect(lambda exc: self.message.setText(f"State changed or request failed: {exc}"))
        QThreadPool.globalInstance().start(task)
