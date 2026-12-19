from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout

from smart_space_desktop.core import demo_data
from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.connection import ConnectionInfo, LinkState
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.theme import C
from smart_space_desktop.ui.pages._fmt import activity_rows
from smart_space_desktop.ui.widgets import (
    BasePage,
    Card,
    Orb,
    Ring,
    build_timeline,
    empty_state,
    pill,
    section,
)

_HERO = {
    LinkState.ONLINE: ("SYSTEM ONLINE", C.ACCENT, "All neural links are active.", 1.0, "ok"),
    LinkState.CHECKING: ("SYNCING…", C.ACCENT2, "Establishing connection to the core.", 1.6, "muted"),
    LinkState.NO_TOKEN: ("TOKEN REQUIRED", C.WARNING, "Add an API token in Settings to wake the core.", 0.6, "warn"),
    LinkState.UNAUTHORIZED: ("ACCESS DENIED", C.DANGER, "The token was rejected. Check it in Settings.", 0.6, "danger"),
    LinkState.UNREACHABLE: ("CORE OFFLINE", C.DANGER, "The backend is unreachable.", 0.5, "danger"),
    LinkState.DEMO: ("DEMO SIMULATION", C.WARNING, "Simulated data — nothing is sent to the backend.", 1.0, "warn"),
}


class DashboardPage(BasePage):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx, "Your space at a glance")
        # ---- hero ----
        hero = Card(glow=True)
        row = QHBoxLayout()
        row.setSpacing(28)
        self.orb = Orb(190)
        row.addWidget(self.orb)
        col = QVBoxLayout()
        col.addStretch(1)
        self.hero_title = QLabel("SYNCING…")
        self.hero_title.setObjectName("Hero")
        self.hero_sub = QLabel("")
        self.hero_sub.setObjectName("Muted")
        self.hero_sub.setWordWrap(True)
        self.hero_pill = pill("—", "muted")
        col.addWidget(self.hero_title)
        col.addWidget(self.hero_sub)
        col.addSpacing(6)
        col.addWidget(self.hero_pill, 0, Qt.AlignmentFlag.AlignLeft)
        col.addStretch(1)
        row.addLayout(col, 1)
        hero.body.addLayout(row)
        self.content_lay.addWidget(hero)

        # ---- rings ----
        self.content_lay.addWidget(section("Device fleet"))
        rings = QHBoxLayout()
        rings.setSpacing(16)
        self.rings: dict[str, Ring] = {}
        for key, label, color in (
            ("total", "Total", C.ACCENT),
            ("online", "Online", C.SUCCESS),
            ("offline", "Offline", C.DANGER),
            ("unknown", "Unknown", C.TEXT2),
        ):
            card = Card(tone={"total": "info", "online": "ok", "offline": "danger", "unknown": "muted"}[key])
            ring = Ring(label, color)
            card.body.addWidget(ring, 0, Qt.AlignmentFlag.AlignCenter)
            self.rings[key] = ring
            rings.addWidget(card, 1)
        self.content_lay.addLayout(rings)

        # ---- feed ----
        self.content_lay.addWidget(section("Live activity"))
        self.feed_box = QVBoxLayout()
        self.content_lay.addLayout(self.feed_box)
        self.content_lay.addStretch(1)

        ctx.refresh_requested.connect(self.refresh)
        ctx.monitor.changed.connect(self._on_conn)
        self._on_conn(ctx.monitor.info)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)

    # ------------------------------------------------------------------ lifecycle
    def showEvent(self, event: object) -> None:
        super().showEvent(event)  # type: ignore[arg-type]
        self.refresh()
        if not self.ctx.settings.demo_mode:
            self.timer.start(self.ctx.settings.poll_seconds * 1000)

    def hideEvent(self, event: object) -> None:
        self.timer.stop()
        super().hideEvent(event)  # type: ignore[arg-type]

    # ------------------------------------------------------------------ data
    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self._render({"devices": demo_data.DEVICES, "activities": demo_data.ACTIVITIES})
            return

        def load() -> dict[str, object]:
            c = self.ctx.client()
            return {
                "devices": c.get(f"{API_PREFIX}/devices", params={"limit": 500}),
                "activities": c.get(f"{API_PREFIX}/activities", params={"limit": 6}),
            }

        self.run(load, self._render, "Cannot load data")  # type: ignore[arg-type]

    def _render(self, data: dict[str, object]) -> None:
        devices = list(data.get("devices") or [])  # type: ignore[call-overload]
        counts = {"total": len(devices), "online": 0, "offline": 0, "unknown": 0}
        for d in devices:
            a = str(d.get("availability", "unknown"))
            counts[a if a in counts else "unknown"] += 1
        for key, ring in self.rings.items():
            ring.set_value(counts[key], counts["total"])
        self.message.setText("" if not self.ctx.settings.demo_mode else "Demo Mode — simulated data.")

        while self.feed_box.count():
            w = self.feed_box.takeAt(0).widget()
            if w:
                w.deleteLater()
        acts = list(data.get("activities") or [])  # type: ignore[call-overload]
        if acts:
            card = Card()
            card.body.addWidget(build_timeline(activity_rows(acts[:6])))
            self.feed_box.addWidget(card)
        else:
            self.feed_box.addWidget(empty_state("≋", "No activity yet. Events will appear here in real time."))

    def _on_conn(self, info: ConnectionInfo) -> None:
        title, color, sub, speed, tone = _HERO[info.state]
        self.hero_title.setText(title)
        self.hero_sub.setText(sub)
        self.orb.set_color(color, speed)
        latency = f" · {info.latency_ms} ms" if info.latency_ms is not None and info.state is LinkState.ONLINE else ""
        self.hero_pill.setText(f"●  {info.state.value.upper()}{latency}")
        self.hero_pill.setProperty("tone", tone)
        from smart_space_desktop.ui.widgets import repolish

        repolish(self.hero_pill)
