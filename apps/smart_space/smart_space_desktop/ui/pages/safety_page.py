from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.theme import C
from smart_space_desktop.ui.widgets import BasePage, Card, alpha, section


class PanicButton(QAbstractButton):
    """Big pulsing emergency-stop button."""

    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(220, 220)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._t = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(40)

    def _tick(self) -> None:
        if self.isVisible():
            self._t += 0.06
            self.update()

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        pulse = 0.5 + 0.5 * math.sin(self._t)
        R = 100.0
        halo = QRadialGradient(c, R * 1.1)
        halo.setColorAt(0.55, alpha(C.DANGER, int(40 + 70 * pulse)))
        halo.setColorAt(1.0, alpha(C.DANGER, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(c, R * 1.1, R * 1.1)
        r = 70.0 + (4 if self.underMouse() else 0)
        body = QRadialGradient(c + QPointF(-r * 0.3, -r * 0.4), r * 1.6)
        body.setColorAt(0, QColor("#FF8FA0"))
        body.setColorAt(0.5, QColor(C.DANGER))
        body.setColorAt(1, QColor("#5A0A1A"))
        p.setBrush(QBrush(body))
        p.setPen(QPen(alpha("#FFFFFF", 90), 1.5))
        p.drawEllipse(c, r, r)
        p.setPen(QPen(alpha(C.DANGER, 160), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, r + 14, r + 14)
        f = QFont(self.font())
        f.setPixelSize(15)
        f.setWeight(QFont.Weight.Bold)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 3)
        p.setFont(f)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), Qt.AlignmentFlag.AlignCenter, "STOP")


class SafetyPage(BasePage):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx, "Safety Center")
        card = Card(tone="danger", glow=True)
        row = QHBoxLayout()
        row.setSpacing(30)
        self.stop = PanicButton()
        self.stop.clicked.connect(self._confirm_stop)
        row.addWidget(self.stop)
        col = QVBoxLayout()
        col.addStretch(1)
        t = QLabel("EMERGENCY STOP")
        t.setObjectName("Hero")
        col.addWidget(t)
        self.info = QLabel(
            "Software command lockout only; it does not stop actions already running on devices."
        )
        self.info.setObjectName("Muted")
        self.info.setWordWrap(True)
        col.addWidget(self.info)
        col.addSpacing(8)
        clear = QPushButton("Clear Emergency Stop")
        clear.setObjectName("Secondary")
        clear.setCursor(Qt.CursorShape.PointingHandCursor)
        clear.clicked.connect(lambda: self._system("clear"))
        self.clear_btn = clear
        h = QHBoxLayout()
        h.addWidget(clear)
        h.addStretch(1)
        col.addLayout(h)
        col.addStretch(1)
        row.addLayout(col, 1)
        card.body.addLayout(row)
        self.content_lay.addWidget(card)

        self.content_lay.addWidget(section("Awaiting confirmation"))
        self.pending = QLabel("")
        self.pending.setObjectName("Muted")
        self.pending.setWordWrap(True)
        pc = Card()
        pc.body.addWidget(self.pending)
        self.content_lay.addWidget(pc)
        self.content_lay.addStretch(1)
        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)  # type: ignore[arg-type]
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.pending.setText("Demo Mode — safety commands are disabled.")
            return

        def load() -> list[dict[str, object]]:
            return self.ctx.client().get(
                f"{API_PREFIX}/commands",
                params={"status": "awaiting_confirmation", "limit": 500},
            )

        def render(commands: list[dict[str, object]]) -> None:
            for c in commands:
                self.ctx.remember_command(c)
            if commands:
                self.pending.setText("Awaiting confirmation: " + ", ".join(str(c.get("command_id")) for c in commands))
            else:
                self.pending.setText("No commands are waiting for human confirmation.")

        self.run(load, render, "Cannot load pending confirmations")

    def _confirm_stop(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — emergency stop not sent.")
            return
        ok = QMessageBox.warning(
            self,
            "Emergency stop",
            "Activate emergency stop? All new device commands will be blocked until you clear it.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if ok == QMessageBox.StandardButton.Yes:
            self._system("activate")

    def _system(self, action: str) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — emergency stop not sent.")
            return
        path = "/system/emergency-stop" if action == "activate" else "/system/emergency-stop/clear"
        self.run(
            lambda: self.ctx.client().post(f"{API_PREFIX}{path}"),
            lambda _: self.message.setText("Emergency stop " + ("activated" if action == "activate" else "cleared") + "."),
            "Safety request failed",
        )
