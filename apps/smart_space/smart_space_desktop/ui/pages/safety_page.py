from __future__ import annotations

from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.core.tasks import Task


class SafetyPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        actions = QHBoxLayout()
        stop = QPushButton("Emergency Stop")
        stop.setObjectName("Danger")
        stop.clicked.connect(lambda: self._system("activate"))
        clear = QPushButton("Clear Emergency Stop")
        clear.setObjectName("Secondary")
        clear.clicked.connect(lambda: self._system("clear"))
        actions.addWidget(stop)
        actions.addWidget(clear)
        actions.addStretch(1)
        outer.addLayout(actions)
        self.message = QLabel("Software command lockout only; it does not stop actions already running on devices.")
        self.message.setObjectName("Small")
        self.message.setWordWrap(True)
        outer.addWidget(self.message)
        self.pending = QLabel("")
        self.pending.setObjectName("Small")
        self.pending.setWordWrap(True)
        outer.addWidget(self.pending)
        outer.addStretch(1)
        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.pending.setText("Demo Mode — safety commands are disabled.")
            return
        pending = [c for c in self.ctx.command_list() if c.get("status") == "awaiting_confirmation"]
        if pending:
            self.pending.setText("Awaiting confirmation: " + ", ".join(str(c.get("command_id")) for c in pending))
        else:
            self.pending.setText("No awaiting-confirmation commands known in this session. Refresh Commands after submitting a risky action.")

    def _system(self, action: str) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — emergency stop not sent.")
            return
        path = "/system/emergency-stop" if action == "activate" else "/system/emergency-stop/clear"

        def submit() -> None:
            self.ctx.client().post(f"{API_PREFIX}{path}")

        task = Task(submit)
        task.signals.done.connect(lambda _: self.message.setText("Emergency stop " + ("activated" if action == "activate" else "cleared") + "."))
        task.signals.failed.connect(lambda exc: self.message.setText(f"Safety request failed: {exc}"))
        QThreadPool.globalInstance().start(task)
