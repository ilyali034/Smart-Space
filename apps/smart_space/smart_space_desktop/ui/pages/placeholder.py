"""Honest stub: describes what the page will show and where its data will come from.
Never fakes data."""

from __future__ import annotations

import enum

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from smart_space_desktop.ui.theme import C
from smart_space_desktop.ui.widgets import Card, Orb, pill


class Availability(enum.Enum):
    PLANNED = ("Planned", "info")
    BACKEND_MISSING = ("Unavailable: missing from backend", "warn")
    COMING_SOON = ("Coming Soon", "violet")


class PlaceholderPage(QWidget):
    def __init__(self, title: str, description: str, source: str, availability: Availability) -> None:
        super().__init__()
        self.setObjectName("Page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 20, 30, 30)
        outer.addStretch(1)

        label, tone = availability.value
        orb = Orb(210, C.ACCENT2 if tone == "violet" else C.WARNING)
        orb.set_color(C.ACCENT2 if tone == "violet" else C.WARNING, 0.5)
        outer.addWidget(orb, 0, Qt.AlignmentFlag.AlignHCenter)

        t = QLabel(title.upper())
        t.setObjectName("Hero")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(t)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(pill(label.upper(), tone))
        row.addStretch(1)
        outer.addLayout(row)

        desc = QLabel(description)
        desc.setObjectName("Muted")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        outer.addWidget(desc)
        src = QLabel(f"Data source: {source}")
        src.setObjectName("Small")
        src.setAlignment(Qt.AlignmentFlag.AlignCenter)
        outer.addWidget(src)

        prompt = Card(glow=True, tone="violet")
        prompt.setMinimumWidth(520)
        prompt.setMaximumWidth(620)
        prompt.body.setContentsMargins(14, 8, 14, 8)
        field = QLineEdit()
        field.setPlaceholderText("✦  Ask Smart Space anything…")
        field.setEnabled(False)
        prompt.body.addWidget(field)
        outer.addWidget(prompt, 0, Qt.AlignmentFlag.AlignHCenter)
        outer.addStretch(2)
