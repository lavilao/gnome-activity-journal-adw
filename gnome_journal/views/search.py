"""Search helpers for activity lists."""

from __future__ import annotations

from gnome_journal.models import Activity


def matches_query(activity: Activity, query: str) -> bool:
    query = query.casefold().strip()
    if not query:
        return True
    return (
        query in activity.title.casefold()
        or query in activity.uri.casefold()
        or query in activity.actor.casefold()
        or query in activity.mime_type.casefold()
    )
