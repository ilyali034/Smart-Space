from __future__ import annotations

from PySide6.QtWidgets import QLineEdit, QVBoxLayout

from smart_space_desktop.core import demo_data
from smart_space_desktop.core.api_client import API_PREFIX
from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.pages._fmt import activity_rows
from smart_space_desktop.ui.widgets import BasePage, Card, build_timeline, empty_state


class ActivityPage(BasePage):
    def __init__(self, ctx: AppContext) -> None:
        super().__init__(ctx, "Event timeline")
        self.kind = QLineEdit()
        self.kind.setPlaceholderText("⌕  Filter kind: device, room, command…")
        self.kind.setMinimumWidth(300)
        self.kind.returnPressed.connect(self.refresh)
        self.actions.addWidget(self.kind)
        self.add_header_button("⟳  Refresh", self.refresh)
        self.holder = QVBoxLayout()
        self.content_lay.addLayout(self.holder)
        self.content_lay.addStretch(1)
        ctx.refresh_requested.connect(self.refresh)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)  # type: ignore[arg-type]
        self.refresh()

    def refresh(self) -> None:
        kind = self.kind.text().strip() or None
        if self.ctx.settings.demo_mode:
            self.message.setText("Demo Mode — simulated activity.")
            items = [a for a in demo_data.ACTIVITIES if not kind or a["kind"] == kind]
            self._render(items)
            return
        params: dict[str, object] = {"limit": 500}
        if kind:
            params["kind"] = kind
        self.run(
            lambda: self.ctx.client().get(f"{API_PREFIX}/activities", params=params),
            self._render,  # type: ignore[arg-type]
            "Cannot load activities",
        )

    def _render(self, activities: list[dict[str, object]]) -> None:
        while self.holder.count():
            w = self.holder.takeAt(0).widget()
            if w:
                w.deleteLater()
        if activities:
            card = Card()
            card.body.addWidget(build_timeline(activity_rows(activities)))
            self.holder.addWidget(card)
        else:
            self.holder.addWidget(empty_state("≋", "No events match."))
        if not self.ctx.settings.demo_mode:
            self.message.setText(f"{len(activities)} events")
