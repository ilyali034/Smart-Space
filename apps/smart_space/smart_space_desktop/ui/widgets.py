"""Reusable futuristic widgets: aurora background, glass cards, AI orb, rings,
switches, tile grid, timeline."""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from PySide6.QtCore import (
    QObject,
    QPointF,
    QRectF,
    QRunnable,
    QThreadPool,
    QTimer,
    QVariantAnimation,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from smart_space_desktop.core.errors import AppError
from smart_space_desktop.ui.theme import C, tone_color


def repolish(w: QWidget) -> None:
    """Re-apply QSS after a dynamic property changed."""
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def _rpen(color: QColor, width: float) -> QPen:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    return pen


def alpha(color: str | QColor, a: int) -> QColor:
    c = QColor(color)
    c.setAlpha(max(0, min(255, a)))
    return c


# --------------------------------------------------------------------------- background
class AuroraRoot(QWidget):
    """Root widget: deep-space background with slowly drifting aurora blobs."""

    _BLOBS = (
        (0.18, 0.20, 0.55, C.ACCENT2, 0.0),
        (0.82, 0.12, 0.45, C.ACCENT, 1.7),
        (0.70, 0.90, 0.55, C.ACCENT3, 3.1),
        (0.10, 0.85, 0.40, C.ACCENT, 4.6),
    )

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("Root")
        self._t = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(60)

    def _tick(self) -> None:
        if self.isVisible():
            self._t += 0.010
            self.update()

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(C.BACKGROUND))
        w, h = self.width(), self.height()
        base = max(w, h)
        for cx, cy, r, col, ph in self._BLOBS:
            x = w * (cx + 0.06 * math.sin(self._t + ph))
            y = h * (cy + 0.06 * math.cos(self._t * 0.8 + ph))
            g = QRadialGradient(QPointF(x, y), base * r)
            g.setColorAt(0.0, alpha(col, 46))
            g.setColorAt(1.0, alpha(col, 0))
            p.fillRect(self.rect(), QBrush(g))
        # faint grid
        p.setPen(QPen(alpha("#FFFFFF", 5), 1))
        step = 48
        for x in range(0, w, step):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, step):
            p.drawLine(0, y, w, y)


# --------------------------------------------------------------------------- glass card
class Card(QFrame):
    """Glass panel. `tone` tints the border/gradient; `glow` adds a soft halo."""

    def __init__(
        self, parent: QWidget | None = None, *, glow: bool = False, tone: str | None = None
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.glow = glow
        self.tone = tone
        self._hover = False
        self.hoverable = False
        self.setProperty("glow", glow)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(22, 20, 22, 20)
        self.body.setSpacing(10)

    def set_tone(self, tone: str | None, glow: bool | None = None) -> None:
        self.tone = tone
        if glow is not None:
            self.glow = glow
        self.update()

    def enterEvent(self, e: object) -> None:
        if self.hoverable:
            self._hover = True
            self.update()
        super().enterEvent(e)  # type: ignore[arg-type]

    def leaveEvent(self, e: object) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(e)  # type: ignore[arg-type]

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        accent = QColor(tone_color(self.tone)) if self.tone else QColor(C.ACCENT)
        r = QRectF(self.rect()).adjusted(1.5, 1.5, -1.5, -1.5)
        path = QPainterPath()
        path.addRoundedRect(r, 20, 20)

        if self.glow:
            for i, a in ((6, 10), (4, 14), (2, 20)):
                p.setPen(QPen(alpha(accent, a), i * 1.4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(path)

        fill = QLinearGradient(r.topLeft(), r.bottomRight())
        fill.setColorAt(0.0, QColor(255, 255, 255, 30 if self._hover else 22))
        fill.setColorAt(1.0, QColor(255, 255, 255, 8))
        p.fillPath(path, QBrush(fill))
        if self.tone:
            tint = QLinearGradient(r.topLeft(), r.bottomRight())
            tint.setColorAt(0.0, alpha(accent, 34))
            tint.setColorAt(0.7, alpha(accent, 0))
            p.fillPath(path, QBrush(tint))

        border = QLinearGradient(r.topLeft(), r.bottomRight())
        border.setColorAt(0.0, alpha(accent, 190 if (self._hover or self.glow) else 110))
        border.setColorAt(0.5, QColor(255, 255, 255, 26))
        border.setColorAt(1.0, alpha(C.ACCENT2, 90 if (self._hover or self.glow) else 50))
        p.setPen(QPen(QBrush(border), 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)


class StatusChip(QLabel):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Chip")
        self.set_status("Checking…", "muted")

    def set_status(self, text: str, tone: str) -> None:
        self.setText(f"●  {text}")
        self.setProperty("tone", tone)
        repolish(self)


def pill(text: str, tone: str = "info") -> QLabel:
    lab = QLabel(text)
    lab.setObjectName("Chip")
    lab.setProperty("tone", tone)
    lab.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    repolish(lab)
    return lab


def section(text: str) -> QLabel:
    lab = QLabel(text.upper())
    lab.setObjectName("Section")
    return lab


# --------------------------------------------------------------------------- AI orb
class Orb(QWidget):
    """Animated AI core: pulsing glow, plasma sphere, orbiting rings and particles."""

    def __init__(self, size: int = 200, color: str = C.ACCENT, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._color = QColor(color)
        self._phase = 0.0
        self._speed = 1.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    def set_color(self, color: str, speed: float = 1.0) -> None:
        self._color = QColor(color)
        self._speed = speed
        self.update()

    def _tick(self) -> None:
        if self.isVisible():
            self._phase += 0.035 * self._speed
            self.update()

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = min(self.width(), self.height())
        c = QPointF(self.width() / 2, self.height() / 2)
        R = s / 2 - 4
        pulse = 0.5 + 0.5 * math.sin(self._phase * 1.6)
        col = self._color

        halo = QRadialGradient(c, R * 1.05)
        halo.setColorAt(0.35, alpha(col, int(60 + 50 * pulse)))
        halo.setColorAt(1.0, alpha(col, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(c, R * 1.05, R * 1.05)

        r = R * (0.50 + 0.025 * pulse)
        core = QRadialGradient(c + QPointF(-r * 0.3, -r * 0.35), r * 1.5)
        core.setColorAt(0.0, QColor(255, 255, 255, 235))
        core.setColorAt(0.25, col.lighter(130))
        core.setColorAt(0.65, alpha(C.ACCENT2, 230))
        core.setColorAt(1.0, QColor(10, 6, 40, 245))
        p.setBrush(QBrush(core))
        p.drawEllipse(c, r, r)

        # plasma swirl
        p.save()
        clip = QPainterPath()
        clip.addEllipse(c, r, r)
        p.setClipPath(clip)
        for i in range(3):
            a = self._phase * (0.8 + i * 0.3) + i * 2.1
            sw = QRadialGradient(c + QPointF(math.cos(a) * r * 0.45, math.sin(a * 1.3) * r * 0.45), r * 0.7)
            sw.setColorAt(0.0, alpha(C.ACCENT3 if i == 1 else col, 120))
            sw.setColorAt(1.0, alpha(col, 0))
            p.setBrush(QBrush(sw))
            p.drawEllipse(c, r, r)
        p.restore()

        # orbit rings
        for i, (rad, w, a0) in enumerate(((0.74, 2.0, 0.0), (0.88, 1.4, 1.9), (1.0, 1.0, 3.7))):
            rr = R * rad
            grad = QConicalGradient(c, -math.degrees(self._phase * (1.0 - i * 0.35)) + a0 * 40)
            grad.setColorAt(0.0, alpha(col, 230))
            grad.setColorAt(0.35, alpha(C.ACCENT2, 120))
            grad.setColorAt(0.6, alpha(col, 0))
            grad.setColorAt(1.0, alpha(col, 230))
            p.setPen(QPen(QBrush(grad), w))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, rr, rr)

        # particles
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(7):
            a = self._phase * (0.6 + (i % 3) * 0.25) + i * 0.9
            rr = R * (0.74 + 0.13 * (i % 3))
            pt = c + QPointF(math.cos(a) * rr, math.sin(a) * rr)
            p.setBrush(alpha("#FFFFFF", 200))
            p.drawEllipse(pt, 2.2, 2.2)
            p.setBrush(alpha(col, 70))
            p.drawEllipse(pt, 5, 5)


# --------------------------------------------------------------------------- ring gauge
class Ring(QWidget):
    def __init__(self, label: str, color: str = C.ACCENT, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.label = label
        self.color = QColor(color)
        self.value = 0
        self.total = 0
        self._shown = 0.0
        self.setMinimumSize(150, 150)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(700)
        self._anim.valueChanged.connect(self._on_anim)

    def _on_anim(self, v: object) -> None:
        self._shown = float(v)  # type: ignore[arg-type]
        self.update()

    def set_value(self, value: int, total: int) -> None:
        self.value, self.total = value, total
        target = (value / total) if total else 0.0
        self._anim.stop()
        self._anim.setStartValue(self._shown)
        self._anim.setEndValue(target)
        self._anim.start()
        self.update()

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = min(self.width(), self.height()) - 16
        rect = QRectF((self.width() - s) / 2, (self.height() - s) / 2, s, s)
        p.setPen(_rpen(QColor(255, 255, 255, 22), 9))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)
        span = int(-360 * 16 * self._shown)
        if span:
            for w, a in ((16, 28), (12, 40)):
                p.setPen(_rpen(alpha(self.color, a), w))
                p.drawArc(rect, 90 * 16, span)
            p.setPen(_rpen(self.color, 9))
            p.drawArc(rect, 90 * 16, span)
        f = QFont(self.font())
        f.setPixelSize(int(s * 0.28))
        f.setWeight(QFont.Weight.Light)
        p.setFont(f)
        p.setPen(QColor(C.TEXT))
        p.drawText(rect.adjusted(0, -s * 0.06, 0, -s * 0.06), Qt.AlignmentFlag.AlignCenter, str(self.value))
        f.setPixelSize(max(10, int(s * 0.085)))
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 2)
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor(C.TEXT2))
        p.drawText(rect.adjusted(0, s * 0.60, 0, 0), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.label.upper())


# --------------------------------------------------------------------------- switch
class Switch(QAbstractButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(50, 28)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(160)
        self._anim.valueChanged.connect(self._on_anim)
        self.toggled.connect(self._animate)

    def _on_anim(self, v: object) -> None:
        self._pos = float(v)  # type: ignore[arg-type]
        self.update()

    def _animate(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def set_checked_silent(self, on: bool) -> None:
        self.blockSignals(True)
        self.setChecked(on)
        self.blockSignals(False)
        self._pos = 1.0 if on else 0.0
        self.update()

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        grad = QLinearGradient(r.topLeft(), r.topRight())
        grad.setColorAt(0, alpha(C.ACCENT, int(40 + 190 * self._pos)))
        grad.setColorAt(1, alpha(C.ACCENT2, int(40 + 190 * self._pos)))
        p.setPen(QPen(QColor(255, 255, 255, 40 if not self.isChecked() else 0), 1))
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * self._pos
        if self._pos > 0.05:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alpha(C.ACCENT, int(70 * self._pos)))
            p.drawEllipse(QPointF(x + d / 2, r.center().y()), d * 0.85, d * 0.85)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C.TEXT) if self.isEnabled() else QColor(C.TEXT2))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))


# --------------------------------------------------------------------------- layout helpers
class TileGrid(QWidget):
    """Responsive grid: equal-width tiles, column count follows available width."""

    def __init__(self, min_tile: int = 300, spacing: int = 16, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Transparent")
        self._min = min_tile
        self._items: list[QWidget] = []
        self._cols = 0
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(spacing)

    def set_widgets(self, widgets: Sequence[QWidget]) -> None:
        for w in self._items:
            self._grid.removeWidget(w)
            w.setParent(None)
            w.deleteLater()
        self._items = list(widgets)
        self._cols = 0
        self._relayout()

    def resizeEvent(self, e: object) -> None:
        super().resizeEvent(e)  # type: ignore[arg-type]
        self._relayout()

    def _relayout(self) -> None:
        cols = max(1, (self.width() + self._grid.spacing()) // (self._min + self._grid.spacing()))
        if cols == self._cols and self._grid.count() == len(self._items):
            return
        self._cols = cols
        for w in self._items:
            self._grid.removeWidget(w)
        for i, w in enumerate(self._items):
            self._grid.addWidget(w, i // cols, i % cols)
            w.show()
        for c in range(cols):
            self._grid.setColumnStretch(c, 1)


class _Bridge(QObject):
    call = Signal(object)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self.call.connect(self._invoke)

    @Slot(object)
    def _invoke(self, fn: Callable[[], None]) -> None:
        fn()


class BasePage(QWidget):
    """Scrollable page shell + safe background work (results always return on the UI thread)."""

    def __init__(self, ctx: object, subtitle: str = "") -> None:
        super().__init__()
        self.setObjectName("Page")
        self.ctx = ctx
        self._bridge = _Bridge(self)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 6, 30, 22)
        outer.setSpacing(10)

        self.head = QHBoxLayout()
        self.subtitle = QLabel(subtitle)
        self.subtitle.setObjectName("Muted")
        self.head.addWidget(self.subtitle, 1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(10)
        self.head.addLayout(self.actions)
        outer.addLayout(self.head)

        self.message = QLabel("")
        self.message.setObjectName("Small")
        self.message.setWordWrap(True)
        outer.addWidget(self.message)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        self.content = QWidget()
        self.content.setObjectName("Transparent")
        self.content_lay = QVBoxLayout(self.content)
        self.content_lay.setContentsMargins(0, 4, 4, 4)
        self.content_lay.setSpacing(16)
        self.scroll.setWidget(self.content)
        outer.addWidget(self.scroll, 1)

    def run(self, fn: Callable[[], object], done: Callable[[object], None], fail_prefix: str) -> None:
        def work() -> None:
            try:
                result = fn()
            except Exception as exc:  # noqa: BLE001 - report to UI
                self._bridge.call.emit(lambda e=exc: self._fail(fail_prefix, e))
                return
            self._bridge.call.emit(lambda: done(result))

        QThreadPool.globalInstance().start(QRunnable.create(work))

    def _fail(self, prefix: str, exc: Exception) -> None:
        text = exc.message if isinstance(exc, AppError) else str(exc)
        self.message.setText(f"{prefix}: {text}")

    def add_header_button(self, text: str, handler: Callable[[], None], obj: str = "Secondary") -> QPushButton:
        b = QPushButton(text)
        b.setObjectName(obj)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda _=False: handler())
        self.actions.addWidget(b)
        return b


# --------------------------------------------------------------------------- timeline
class TimelineRow(QWidget):
    RAIL = 34

    def __init__(self, tone: str, last: bool, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.tone, self.last = tone, last
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(self.RAIL + 8, 8, 4, 12)
        self.lay.setSpacing(2)

    def paintEvent(self, _: object) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        col = QColor(tone_color(self.tone))
        x, y = self.RAIL / 2, 20
        if not self.last:
            ln = QLinearGradient(x, y, x, self.height())
            ln.setColorAt(0, alpha(col, 120))
            ln.setColorAt(1, alpha(C.ACCENT2, 20))
            p.setPen(QPen(QBrush(ln), 1.4))
            p.drawLine(QPointF(x, y), QPointF(x, self.height()))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(alpha(col, 50))
        p.drawEllipse(QPointF(x, y), 9, 9)
        p.setBrush(col)
        p.drawEllipse(QPointF(x, y), 4, 4)


def build_timeline(rows: Sequence[tuple[str, str, str, str]]) -> QWidget:
    """rows: (tone, title, subtitle, meta)"""
    box = QWidget()
    box.setObjectName("Transparent")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(0)
    for i, (tone, title, sub, meta) in enumerate(rows):
        row = TimelineRow(tone, last=i == len(rows) - 1)
        head = QHBoxLayout()
        t = QLabel(title)
        t.setObjectName("Big")
        t.setWordWrap(True)
        head.addWidget(t, 1)
        m = QLabel(meta)
        m.setObjectName("Mono")
        head.addWidget(m)
        row.lay.addLayout(head)
        if sub:
            s = QLabel(sub)
            s.setObjectName("Muted")
            s.setWordWrap(True)
            row.lay.addWidget(s)
        lay.addWidget(row)
    return box


def empty_state(glyph: str, text: str) -> Card:
    card = Card()
    card.body.setContentsMargins(30, 40, 30, 40)
    g = QLabel(glyph)
    g.setAlignment(Qt.AlignmentFlag.AlignCenter)
    g.setStyleSheet(f"font-size: 42px; color: {C.ACCENT};")
    t = QLabel(text)
    t.setObjectName("Muted")
    t.setAlignment(Qt.AlignmentFlag.AlignCenter)
    t.setWordWrap(True)
    card.body.addWidget(g)
    card.body.addWidget(t)
    return card
