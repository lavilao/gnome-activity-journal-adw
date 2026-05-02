"""Small DBus client for Zeitgeist.

Zeitgeist installations differ slightly by distribution. The client keeps the
DBus interaction isolated and parses common event layouts defensively.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from gnome_journal.models import Activity, ActivityType, EventType

BUS_NAME = "org.gnome.zeitgeist.Engine"
OBJECT_PATH = "/org/gnome/zeitgeist/log/activity"
INTERFACE = "org.gnome.zeitgeist.Log"


class ZeitgeistUnavailable(RuntimeError):
    pass


class ZeitgeistClient:
    def __init__(self) -> None:
        self._proxy: Any = None

    def connect(self) -> None:
        try:
            import dbus
        except ImportError as exc:
            raise ZeitgeistUnavailable("python3-dbus is not installed") from exc

        try:
            bus = dbus.SessionBus()
            obj = bus.get_object(BUS_NAME, OBJECT_PATH)
            self._proxy = dbus.Interface(obj, INTERFACE)
        except Exception as exc:
            raise ZeitgeistUnavailable("Zeitgeist DBus service is not available") from exc

    def find_events(self, *, since: datetime, limit: int = 500) -> list[Activity]:
        if self._proxy is None:
            self.connect()

        start_ms = int(since.timestamp() * 1000)
        end_ms = int(datetime.now().timestamp() * 1000)

        try:
            import dbus

            timerange = dbus.Struct((start_ms, end_ms), signature="(xx)")
            templates = dbus.Array([], signature="(asaasay)")
            raw_events = self._proxy.FindEvents(timerange, templates, 0, limit, 2)
        except Exception:
            raw_events = self._proxy.FindEvents((start_ms, end_ms), [], 0, limit, 2)

        return [activity for event in raw_events if (activity := parse_event(event))]


def parse_event(event: Any) -> Activity | None:
    try:
        event_info = list(event[0])
        subjects = list(event[1])
    except Exception:
        return None

    if not subjects:
        return None

    subject = list(subjects[0])
    uri = text_at(subject, 0)
    if not uri:
        return None

    timestamp = timestamp_from_event(event_info)
    interpretation = event_interpretation(event_info)
    actor = text_at(event_info, 4)
    mime_type = text_at(subject, 4)
    origin = text_at(subject, 3)
    title = text_at(subject, 6) or title_from_uri(uri)

    return Activity(
        id=text_at(event_info, 0) or f"{uri}-{timestamp.timestamp()}",
        activity_type=activity_type_from(uri, mime_type),
        title=title,
        uri=uri,
        timestamp=timestamp,
        event_type=event_type_from(interpretation),
        actor=actor,
        origin=origin,
        mime_type=mime_type,
    )


def timestamp_from_event(event_info: list[Any]) -> datetime:
    raw = 0
    for value in event_info[1:]:
        try:
            raw = int(value)
            break
        except (TypeError, ValueError):
            continue
    if raw <= 0:
        return datetime.fromtimestamp(0)
    if raw > 10_000_000_000_000:
        raw = raw // 1000
    if raw > 10_000_000_000:
        raw = raw // 1000
    return datetime.fromtimestamp(raw / 1000 if raw > 10_000_000_000 else raw)


def event_interpretation(event_info: list[Any]) -> str:
    for value in event_info[1:4]:
        text = str(value)
        lowered = text.casefold()
        if lowered.startswith(("http://", "https://", "zg:", "nfo:", "access", "modify", "create")):
            return text
    return ""


def activity_type_from(uri: str, mime_type: str) -> ActivityType:
    if uri.startswith("file://"):
        return ActivityType.FILE
    if uri.startswith(("http://", "https://")):
        return ActivityType.WEB
    if uri.startswith("mailto:"):
        return ActivityType.EMAIL
    if uri.startswith("application://") or mime_type == "application/x-desktop":
        return ActivityType.APPLICATION
    return ActivityType.UNKNOWN


def event_type_from(interpretation: str) -> EventType:
    value = interpretation.casefold()
    if "create" in value:
        return EventType.CREATED
    if "modify" in value or "edit" in value:
        return EventType.MODIFIED
    if "delete" in value:
        return EventType.DELETED
    if "send" in value:
        return EventType.SENT
    if "receive" in value:
        return EventType.RECEIVED
    return EventType.ACCESSED


def title_from_uri(uri: str) -> str:
    if uri.startswith("file://"):
        path = Path(unquote(urlparse(uri).path))
        return path.name or str(path)
    if uri.startswith(("http://", "https://")):
        parsed = urlparse(uri)
        return parsed.netloc or uri
    if uri.startswith("mailto:"):
        return uri.removeprefix("mailto:")
    return uri


def text_at(values: list[Any], index: int) -> str:
    if len(values) <= index or values[index] is None:
        return ""
    return str(values[index])
