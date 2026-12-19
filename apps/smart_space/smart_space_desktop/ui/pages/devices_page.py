from __future__ import annotations

import uuid

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QSlider, QVBoxLayout, QWidget

from smart_space_desktop.core import demo_data
from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.theme import C
from smart_space_desktop.ui.widgets import BasePage, Card, Switch, TileGrid, empty_state, pill

_GLYPH = {"light": "✦", "switch": "⏻", "sensor": "◎", "climate": "❖", "camera": "◉"}
_AVAIL = {"online": "ok", "offline": "danger"}


def is_on(device: dict[str, object]) -> bool:
    st = device.get("state") or {}
    if not isinstance(st, dict):
        return False
    v = st.get("on", st.get("power"))
    return v is True or str(v).lower() in ("on", "true", "1")


class DeviceTile(Card):
    def __init__(self, device: dict[str, object], send) -> None:  # type: ignore[no-untyped-def]
        avail = str(device.get("availability", "unknown"))
        caps = {str(c) for c in (device.get("capabilities") or [])}  # type: ignore[attr-defined]
        on = is_on(device)
        super().__init__(glow=on and avail == "online", tone="info" if on else _AVAIL.get(avail))
        self.hoverable = True
        self.device = device
        self.setMinimumHeight(170)

        top = QHBoxLayout()
        icon = QLabel(_GLYPH.get(str(device.get("type", "")), "◈"))
        icon.setFixedSize(44, 44)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        col = C.ACCENT if on else C.TEXT2
        icon.setStyleSheet(
            f"font-size: 22px; color: {col}; border-radius: 14px;"
            f"background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.10);"
        )
        top.addWidget(icon)
        names = QVBoxLayout()
        names.setSpacing(0)
        n = QLabel(str(device.get("name", "")))
        n.setObjectName("Big")
        s = QLabel(f"{device.get('type', '')} · {device.get('slug', '')}")
        s.setObjectName("Mono")
        names.addWidget(n)
        names.addWidget(s)
        top.addLayout(names, 1)
        if "on_off" in caps:
            self.switch = Switch()
            self.switch.set_checked_silent(on)
            self.switch.setEnabled(avail != "offline")
            self.switch.toggled.connect(lambda v: send(device, "turn_on" if v else "turn_off", {}))
            top.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignTop)
        self.body.addLayout(top)

        if "brightness" in caps:
            st = device.get("state") or {}
            val = int(st.get("brightness", 50)) if isinstance(st, dict) else 50  # type: ignore[call-overload]
            row = QHBoxLayout()
            lab = QLabel(f"{val}%")
            lab.setObjectName("Mono")
            lab.setFixedWidth(36)
            sl = QSlider(Qt.Orientation.Horizontal)
            sl.setRange(0, 100)
            sl.setValue(val)
            sl.setEnabled(avail != "offline")
            sl.valueChanged.connect(lambda v: lab.setText(f"{v}%"))
            sl.sliderReleased.connect(lambda: send(device, "set_brightness", {"brightness": sl.value()}))
            row.addWidget(sl, 1)
            row.addWidget(lab)
            self.body.addLayout(row)

        self.body.addStretch(1)
        foot = QHBoxLayout()
        foot.addWidget(pill(avail.upper(), _AVAIL.get(avail, "muted")))
        st = device.get("state") or {}
        if isinstance(st, dict):
            for k, v in list(st.items())[:2]:
                if k in ("on", "brightness"):
                    continue
                foot.addWidget(pill(f"{k}: {v}", "violet"))
        foot.addStretch(1)
        self.body.addLayout(foot)


class DevicesPage(BasePage):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx, "Every node in your space")
        self.devices: list[dict[str, object]] = []
        self.search = QLineEdit()
        self.search.setPlaceholderText("⌕  Search devices…")
        self.search.setMinimumWidth(260)
        self.search.textChanged.connect(self._filter)
        self.actions.addWidget(self.search)
        self.add_header_button("⟳  Refresh", self.refresh)

        self.grid = TileGrid(300)
        self.content_lay.addWidget(self.grid)
        self.empty_holder = QVBoxLayout()
        self.content_lay.addLayout(self.empty_holder)
        self.content_lay.addStretch(1)

        ctx.refresh_requested.connect(self.refresh)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)

        self.room_filter = QComboBox()
        self.room_filter.setPlaceholderText("Filter by room")
        self.room_filter.setMinimumWidth(200)
        self.room_filter.currentTextChanged.connect(self._filter)
        self.actions.addWidget(self.room_filter)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)  # type: ignore[arg-type]
        self.refresh()
        if not self.ctx.settings.demo_mode:
            self.timer.start(self.ctx.settings.poll_seconds * 1000)

    def hideEvent(self, event: object) -> None:
        self.timer.stop()
        super().hideEvent(event)  # type: ignore[arg-type]

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — simulated devices; commands are not sent.")
            rooms = {str(r["id"]): str(r["name"]) for r in demo_data.ROOMS}
            devices = [{**d, "room": rooms.get(str(d.get("room_id")), "Unknown")} for d in demo_data.DEVICES]
            self._set(devices)
            return

        def load() -> dict[str, object]:
            client = self.ctx.client()
            devices = client.get(f"{API_PREFIX}/devices", params={"limit": 500})
            rooms = client.get(f"{API_PREFIX}/rooms", params={"limit": 500})
            names = {str(r["id"]): str(r["name"]) for r in rooms}
            enriched = [{**d, "room": names.get(str(d.get("room_id")), "Unknown")} for d in devices]
            return {"devices": enriched}

        self.run(load, lambda data: self._set(list(data["devices"])), "Cannot load devices")

    def _set(self, devices: list[dict[str, object]]) -> None:
        self.devices = devices
        self.room_filter.blockSignals(True)
        self.room_filter.clear()
        self.room_filter.addItem("All rooms", "")
        rooms = sorted({str(d.get("room", "Unknown")) for d in devices})
        for room in rooms:
            if room != "Unknown":
                self.room_filter.addItem(room, room)
        self.room_filter.blockSignals(False)
        self._filter()

    def _filter(self) -> None:
        q = self.search.text().strip().lower()
        room = self.room_filter.currentData() or ""
        shown = [
            d for d in self.devices
            if (q in str(d.get("name", "")).lower() or q in str(d.get("slug", "")).lower())
            and (room == "" or d.get("room") == room)
        ]
        self._render(shown)

    def _render(self, devices: list[dict[str, object]]) -> None:
        self.grid.set_widgets([DeviceTile(d, self._submit) for d in devices])
        while self.empty_holder.count():
            w = self.empty_holder.takeAt(0).widget()
            if w:
                w.deleteLater()
        if not devices:
            self.empty_holder.addWidget(empty_state("◉", "No devices to show."))
        if not self.ctx.settings.demo_mode:
            self.message.setText(f"{len(devices)} devices")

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

        self.run(submit, self._submitted, "Command failed")  # type: ignore[arg-type]

    def _submitted(self, command: dict[str, object]) -> None:
        self.ctx.remember_command(command)
        reasons = command.get("decision_reasons") or []
        self.message.setText(f"Command {command.get('status')}" + (f" — {', '.join(map(str, reasons))}" if reasons else ""))
        self.refresh()
