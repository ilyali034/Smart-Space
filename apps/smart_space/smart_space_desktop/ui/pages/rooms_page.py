from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout

from smart_space_desktop.core import demo_data
from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.theme import C
from smart_space_desktop.ui.widgets import BasePage, Card, TileGrid, empty_state, section


class RoomTile(Card):
    def __init__(self, room: dict[str, object], on_rename, on_delete) -> None:  # type: ignore[no-untyped-def]
        super().__init__(tone="violet")
        self.hoverable = True
        self.setMinimumHeight(170)
        top = QHBoxLayout()
        name = QLabel(str(room.get("name", "")))
        name.setStyleSheet("font-size: 20px; font-weight: 600;")
        top.addWidget(name, 1)
        count = QLabel(str(room.get("device_count", 0)))
        count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count.setFixedSize(46, 46)
        count.setStyleSheet(
            f"font-size: 20px; font-weight: 300; color: {C.ACCENT}; border-radius: 23px;"
            f"border: 2px solid rgba(61,232,255,0.55); background: rgba(61,232,255,0.08);"
        )
        top.addWidget(count)
        self.body.addLayout(top)
        slug = QLabel(f"/{room.get('slug', '')}")
        slug.setObjectName("Mono")
        self.body.addWidget(slug)
        dev = QLabel("devices connected")
        dev.setObjectName("Small")
        self.body.addWidget(dev)
        self.body.addStretch(1)
        row = QHBoxLayout()
        rn = QPushButton("✎  Rename")
        rn.setObjectName("Ghost")
        rn.setCursor(Qt.CursorShape.PointingHandCursor)
        rn.clicked.connect(lambda _=False: on_rename(room))
        dl = QPushButton("Delete")
        dl.setObjectName("Danger")
        dl.setCursor(Qt.CursorShape.PointingHandCursor)
        dl.clicked.connect(lambda _=False: on_delete(room))
        row.addWidget(rn)
        row.addStretch(1)
        row.addWidget(dl)
        self.body.addLayout(row)


class RoomsPage(BasePage):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx, "Zones of your space")
        self.rename_id: str | None = None
        self.add_header_button("⟳  Refresh", self.refresh)

        form = Card(glow=True)
        form.body.addWidget(section("New room"))
        row = QHBoxLayout()
        self.slug = QLineEdit()
        self.slug.setPlaceholderText("room_slug")
        self.name = QLineEdit()
        self.name.setPlaceholderText("Room name")
        self.action = QPushButton("＋  Add Room")
        self.action.setObjectName("Primary")
        self.action.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action.clicked.connect(self.submit)
        row.addWidget(self.slug, 1)
        row.addWidget(self.name, 2)
        row.addWidget(self.action)
        form.body.addLayout(row)
        self.content_lay.addWidget(form)

        self.grid = TileGrid(280)
        self.content_lay.addWidget(self.grid)
        self.empty_holder = QVBoxLayout()
        self.content_lay.addLayout(self.empty_holder)
        self.content_lay.addStretch(1)
        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)  # type: ignore[arg-type]
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — simulated rooms.")
            self._render(demo_data.ROOMS)
            return

        def load() -> list[dict[str, object]]:
            c = self.ctx.client()
            result = []
            for room in c.get(f"{API_PREFIX}/rooms", params={"limit": 500}):
                devices = c.get(f"{API_PREFIX}/devices", params={"room_id": room["id"], "limit": 500})
                result.append({**room, "device_count": len(devices)})
            return result

        self.run(load, self._render, "Cannot load rooms")  # type: ignore[arg-type]

    def submit(self) -> None:
        name = self.name.text().strip()
        if not name:
            self.message.setText("Enter a room name.")
            return
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — room not changed.")
            return
        if self.rename_id:
            rid = self.rename_id
            self.run(
                lambda: self.ctx.client().put(f"{API_PREFIX}/rooms/{rid}", json_body={"name": name}),
                lambda _: self._renamed(),
                "Cannot save room",
            )
        else:
            slug = self.slug.text().strip()
            if not slug:
                self.message.setText("Enter a room slug.")
                return
            self.run(
                lambda: self.ctx.client().post(f"{API_PREFIX}/rooms", json_body={"slug": slug, "name": name}),
                lambda _: self._created(),
                "Cannot save room",
            )

    def _created(self) -> None:
        self.slug.clear()
        self.name.clear()
        self.message.setText("Room created")
        self.refresh()

    def _render(self, rooms: list[dict[str, object]]) -> None:
        self.grid.set_widgets([RoomTile(r, self.rename_room, self.delete_room) for r in rooms])
        while self.empty_holder.count():
            w = self.empty_holder.takeAt(0).widget()
            if w:
                w.deleteLater()
        if not rooms:
            self.empty_holder.addWidget(empty_state("⬡", "No rooms yet. Create the first zone above."))
        if not self.ctx.settings.demo_mode:
            self.message.setText(f"{len(rooms)} rooms")

    def rename_room(self, room: dict[str, object]) -> None:
        self.rename_id = str(room["id"])
        self.name.setText(str(room.get("name", "")))
        self.slug.setText(str(room.get("slug", "")))
        self.slug.setEnabled(False)
        self.action.setText("✓  Save Name")
        self.name.setFocus()

    def _renamed(self) -> None:
        self.rename_id = None
        self.slug.setEnabled(True)
        self.slug.clear()
        self.name.clear()
        self.action.setText("＋  Add Room")
        self.message.setText("Room renamed")
        self.refresh()

    def delete_room(self, room: dict[str, object]) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — room not changed.")
            return
        ok = QMessageBox.question(
            self, "Delete room", f"Delete room “{room.get('name')}”? This cannot be undone."
        )
        if ok != QMessageBox.StandardButton.Yes:
            return
        self.run(
            lambda: self.ctx.client().delete(f"{API_PREFIX}/rooms/{room['id']}"),
            lambda _: self.refresh(),
            "Cannot delete room",
        )
