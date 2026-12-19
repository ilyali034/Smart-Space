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


class RoomsPage(QWidget):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        self.rename_id: str | None = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)

        top = QHBoxLayout()
        self.slug = QLineEdit()
        self.slug.setPlaceholderText("room_slug")
        self.name = QLineEdit()
        self.name.setPlaceholderText("Room name")
        self.action = QPushButton("Add Room")
        self.action.setObjectName("Primary")
        self.action.clicked.connect(self.submit)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh)
        top.addWidget(self.slug, 1)
        top.addWidget(self.name, 2)
        top.addWidget(self.action)
        top.addWidget(refresh)
        outer.addLayout(top)

        self.message = QLabel("")
        self.message.setObjectName("Small")
        outer.addWidget(self.message)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Slug", "Devices", "Actions"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        outer.addWidget(self.table, 1)

        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — no backend rooms are loaded.")
            self._render([])
            return

        def load() -> list[dict[str, object]]:
            rooms = self.ctx.client().get(f"{API_PREFIX}/rooms", params={"limit": 500})
            result: list[dict[str, object]] = []
            for room in rooms:
                devices = self.ctx.client().get(
                    f"{API_PREFIX}/devices",
                    params={"room_id": room["id"], "limit": 500},
                )
                result.append({**room, "device_count": len(devices)})
            return result

        task = Task(load)
        task.signals.done.connect(self._render)
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot load rooms: {exc}"))
        QThreadPool.globalInstance().start(task)

    def submit(self) -> None:
        name = self.name.text().strip()
        if not name:
            self.message.setText("Enter a room name.")
            return
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — room not changed.")
            return

        if self.rename_id:
            task = Task(lambda: self.ctx.client().put(
                f"{API_PREFIX}/rooms/{self.rename_id}",
                json_body={"name": name},
            ))
            task.signals.done.connect(lambda _: self._renamed())
        else:
            slug = self.slug.text().strip()
            if not slug:
                self.message.setText("Enter a room slug.")
                return
            task = Task(lambda: self.ctx.client().post(
                f"{API_PREFIX}/rooms",
                json_body={"slug": slug, "name": name},
            ))
            task.signals.done.connect(lambda _: self._created())
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot save room: {exc}"))
        QThreadPool.globalInstance().start(task)

    def _created(self) -> None:
        self.slug.clear()
        self.name.clear()
        self.message.setText("Room created")
        self.refresh()

    def _render(self, rooms: list[dict[str, object]]) -> None:
        self.table.setRowCount(0)
        for row, room in enumerate(rooms):
            self.table.insertRow(row)
            values = [str(room.get("name", "")), str(room.get("slug", "")), str(room.get("device_count", 0))]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, col, item)

            buttons = QWidget()
            layout = QHBoxLayout(buttons)
            layout.setContentsMargins(4, 2, 4, 2)
            rename = QPushButton("Rename")
            rename.setObjectName("Secondary")
            rename.clicked.connect(lambda _=False, r=room: self.rename_room(r))
            delete = QPushButton("Delete")
            delete.setObjectName("Danger")
            delete.clicked.connect(lambda _=False, r=room: self.delete_room(r))
            layout.addWidget(rename)
            layout.addWidget(delete)
            layout.addStretch(1)
            self.table.setCellWidget(row, 3, buttons)
        self.message.setText(f"Loaded {len(rooms)} rooms")

    def rename_room(self, room: dict[str, object]) -> None:
        self.rename_id = str(room["id"])
        self.name.setText(str(room.get("name", "")))
        self.slug.setText(str(room.get("slug", "")))
        self.slug.setEnabled(False)
        self.action.setText("Save Name")

    def _renamed(self) -> None:
        self.rename_id = None
        self.slug.setEnabled(True)
        self.slug.clear()
        self.name.clear()
        self.action.setText("Add Room")
        self.message.setText("Room renamed")
        self.refresh()

    def delete_room(self, room: dict[str, object]) -> None:
        task = Task(lambda: self.ctx.client().delete(f"{API_PREFIX}/rooms/{room['id']}"))
        task.signals.done.connect(lambda _: self.refresh())
        task.signals.failed.connect(lambda exc: self.message.setText(f"Cannot delete room: {exc}"))
        QThreadPool.globalInstance().start(task)
