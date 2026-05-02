"""Activity loading, grouping, and filtering."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree

from gnome_journal.models import Activity, ActivityGroup, ActivityType, EventType
from gnome_journal.zeitgeist_client import ZeitgeistClient

log = logging.getLogger(__name__)


@dataclass
class ActivityStore:
    zeitgeist: ZeitgeistClient = field(default_factory=ZeitgeistClient)
    activities: list[Activity] = field(default_factory=list)
    using_fallback: bool = False
    last_error: str = ""

    def load(self, *, force: bool = False, days: int = 30, limit: int = 500) -> bool:
        if self.activities and not force:
            return True

        since = datetime.now() - timedelta(days=days)
        self.using_fallback = False
        self.last_error = ""

        try:
            self.activities = self.zeitgeist.find_events(since=since, limit=limit)
        except Exception as exc:
            self.last_error = str(exc)
            log.warning("Zeitgeist unavailable: %s", exc)
            self.activities = []

        if not self.activities:
            self.using_fallback = True
            self.activities = load_recent_file_fallback(limit=limit)

        self.activities.sort(key=lambda activity: activity.timestamp, reverse=True)
        return True

    def refresh(self) -> bool:
        return self.load(force=True)

    def filtered(
        self,
        query: str = "",
        activity_type: ActivityType | None = None,
    ) -> list[Activity]:
        query = query.casefold().strip()
        result = self.activities

        if activity_type:
            result = [item for item in result if item.activity_type == activity_type]

        if query:
            result = [
                item
                for item in result
                if query in item.title.casefold()
                or query in item.uri.casefold()
                or query in item.actor.casefold()
                or query in item.mime_type.casefold()
            ]

        return result

    def grouped(self, activities: list[Activity]) -> list[ActivityGroup]:
        groups: dict[str, ActivityGroup] = {}
        for activity in activities:
            key = activity.timestamp.strftime("%Y-%m-%d")
            if key not in groups:
                groups[key] = ActivityGroup(
                    title=group_title(activity.timestamp),
                    date=activity.timestamp,
                    activities=[],
                )
            groups[key].activities.append(activity)
        return sorted(groups.values(), key=lambda group: group.date, reverse=True)


def group_title(timestamp: datetime) -> str:
    today = datetime.now().date()
    date = timestamp.date()
    if date == today:
        return "Today"
    if date == today - timedelta(days=1):
        return "Yesterday"
    if date >= today - timedelta(days=6):
        return timestamp.strftime("%A")
    return timestamp.strftime("%B %-d, %Y")


def load_recent_file_fallback(limit: int = 200) -> list[Activity]:
    """Fallback data source using GTK's recently-used XBEL file."""
    xbel = Path.home() / ".local/share/recently-used.xbel"
    if not xbel.exists():
        return []

    try:
        root = ElementTree.parse(xbel).getroot()
    except ElementTree.ParseError:
        return []

    namespace = {"xbel": "http://www.freedesktop.org/standards/desktop-bookmarks"}
    activities: list[Activity] = []
    for index, bookmark in enumerate(root.findall("xbel:bookmark", namespace)):
        href = bookmark.attrib.get("href", "")
        if not href.startswith("file://"):
            continue

        modified = bookmark.attrib.get("modified") or bookmark.attrib.get("visited")
        timestamp = parse_xbel_timestamp(modified)
        path = Path(href.removeprefix("file://"))
        title = path.name or href
        info = bookmark.find("xbel:info", namespace)
        mime = ""
        app = ""
        if info is not None:
            mime_node = info.find(".//{http://www.freedesktop.org/standards/shared-mime-info}mime-type")
            if mime_node is not None:
                mime = mime_node.attrib.get("type", "")
            app_node = info.find(".//{http://www.freedesktop.org/standards/desktop-bookmarks}application")
            if app_node is not None:
                app = app_node.attrib.get("name", "")

        activities.append(
            Activity(
                id=f"recent-{index}",
                activity_type=ActivityType.FILE,
                title=title,
                uri=f"file://{quote(str(path))}",
                timestamp=timestamp,
                event_type=EventType.ACCESSED,
                actor=app,
                mime_type=mime,
            )
        )

    return sorted(activities, key=lambda item: item.timestamp, reverse=True)[:limit]


def parse_xbel_timestamp(value: str | None) -> datetime:
    if not value:
        return datetime.fromtimestamp(0)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
