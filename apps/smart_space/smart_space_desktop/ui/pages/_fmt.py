"""Small formatting helpers shared by pages."""

from __future__ import annotations

from datetime import datetime

_KIND_TONE = {"command": "info", "device": "violet", "room": "ok", "system": "warn"}


def fmt_time(value: object) -> str:
    text = str(value or "")
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).strftime("%H:%M · %d %b")
    except ValueError:
        return text


def activity_rows(items: list[dict[str, object]]) -> list[tuple[str, str, str, str]]:
    rows = []
    for a in items:
        kind = str(a.get("kind", ""))
        title = str(a.get("summary") or a.get("action") or kind)
        sub = " · ".join(x for x in (kind, str(a.get("action", "")), str(a.get("target") or "")) if x)
        rows.append((_KIND_TONE.get(kind, "info"), title, sub, fmt_time(a.get("occurred_at"))))
    return rows
