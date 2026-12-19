from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from smart_space_desktop.core import demo_data
from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.pages._fmt import fmt_time
from smart_space_desktop.ui.widgets import BasePage, Card, empty_state, pill

_TONE = {
    "awaiting_confirmation": "warn",
    "acknowledged": "ok", "executed": "ok", "succeeded": "ok", "completed": "ok",
    "rejected": "danger", "failed": "danger", "expired": "danger", "denied": "danger",
}


class CommandCard(Card):
    def __init__(self, command: dict[str, object], on_confirm) -> None:  # type: ignore[no-untyped-def]
        status = str(command.get("status", ""))
        tone = _TONE.get(status, "info")
        super().__init__(glow=status == "awaiting_confirmation", tone=tone)
        top = QHBoxLayout()
        a = QLabel(str(command.get("action", "")).replace("_", " ").upper())
        a.setStyleSheet("font-size: 16px; font-weight: 600; letter-spacing: 2px;")
        top.addWidget(a, 1)
        top.addWidget(pill(status.replace("_", " ").upper(), tone))
        self.body.addLayout(top)
        reasons = ", ".join(str(r) for r in (command.get("decision_reasons") or []))  # type: ignore[attr-defined]
        if reasons:
            r = QLabel(reasons)
            r.setObjectName("Muted")
            r.setWordWrap(True)
            self.body.addWidget(r)
        meta = []
        if command.get("expires_at"):
            meta.append(f"expires {fmt_time(command['expires_at'])}")
        if command.get("acked_at"):
            meta.append(f"acknowledged {fmt_time(command['acked_at'])}")
        meta.append(str(command.get("command_id", "")))
        m = QLabel("  ·  ".join(meta))
        m.setObjectName("Mono")
        self.body.addWidget(m)
        if status == "awaiting_confirmation":
            row = QHBoxLayout()
            ok = QPushButton("✓  Confirm")
            ok.setObjectName("Primary")
            no = QPushButton("✕  Reject")
            no.setObjectName("Danger")
            for b in (ok, no):
                b.setCursor(Qt.CursorShape.PointingHandCursor)
            ok.clicked.connect(lambda _=False: on_confirm(command, True))
            no.clicked.connect(lambda _=False: on_confirm(command, False))
            row.addWidget(ok)
            row.addWidget(no)
            row.addStretch(1)
            self.body.addLayout(row)


class CommandsPage(BasePage):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx, "Command stream")
        self.add_header_button("⟳  Refresh", self.refresh)
        self.message.setText("Latest commands from the backend.")
        self.list = QVBoxLayout()
        self.list.setSpacing(14)
        self.content_lay.addLayout(self.list)
        self.content_lay.addStretch(1)
        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)  # type: ignore[arg-type]
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — simulated commands.")
            self._draw(demo_data.COMMANDS)
            return

        def load() -> list[dict[str, object]]:
            return self.ctx.client().get(f"{API_PREFIX}/commands", params={"limit": 500})

        self.run(load, self._render, "Cannot refresh commands")

    def _render(self, commands: list[dict[str, object]]) -> None:
        for c in commands:
            self.ctx.remember_command(c)
        self._draw(commands)

    def _draw(self, commands: list[dict[str, object]]) -> None:
        while self.list.count():
            w = self.list.takeAt(0).widget()
            if w:
                w.deleteLater()
        if not commands:
            self.list.addWidget(empty_state("⌁", "No commands found."))
            return
        for c in commands:
            self.list.addWidget(CommandCard(c, self._confirm))

    def _confirm(self, command: dict[str, object], confirm: bool) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — nothing sent.")
            return
        cid = str(command.get("command_id", ""))
        action = "confirm" if confirm else "reject"

        def done(result: dict[str, object]) -> None:
            self.ctx.remember_command(result)
            self.message.setText(f"Command is now {result.get('status')}")
            self.refresh()

        self.run(
            lambda: self.ctx.client().post(f"{API_PREFIX}/commands/{cid}/{action}"),
            done,  # type: ignore[arg-type]
            "State changed or request failed",
        )
