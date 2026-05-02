"""Domain models for activity history."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from urllib.parse import unquote, urlparse


class ActivityType(StrEnum):
    FILE = "file"
    WEB = "web"
    EMAIL = "email"
    CONTACT = "contact"
    APPLICATION = "application"
    UNKNOWN = "unknown"


class EventType(StrEnum):
    ACCESSED = "accessed"
    CREATED = "created"
    MODIFIED = "modified"
    DELETED = "deleted"
    MOVED = "moved"
    SENT = "sent"
    RECEIVED = "received"


@dataclass(frozen=True)
class Activity:
    id: str
    activity_type: ActivityType
    title: str
    uri: str
    timestamp: datetime
    event_type: EventType = EventType.ACCESSED
    actor: str = ""
    origin: str = ""
    mime_type: str = ""
    text: str = ""
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def subtitle(self) -> str:
        pieces = [self.display_timestamp]
        if self.actor:
            pieces.append(clean_actor_name(self.actor))
        if self.mime_type:
            pieces.append(self.mime_type)
        return " · ".join(p for p in pieces if p)

    @property
    def display_timestamp(self) -> str:
        now = datetime.now(tz=self.timestamp.tzinfo)
        diff = now - self.timestamp
        if diff.total_seconds() < 60:
            return "Just now"
        if diff.total_seconds() < 3600:
            minutes = int(diff.total_seconds() // 60)
            return f"{minutes} min ago"
        if diff.days == 0:
            return self.timestamp.strftime("%-I:%M %p")
        if diff.days == 1:
            return "Yesterday"
        if diff.days < 7:
            return self.timestamp.strftime("%A")
        return self.timestamp.strftime("%b %-d, %Y")

    @property
    def path(self) -> Path | None:
        if not self.uri.startswith("file://"):
            return None
        parsed = urlparse(self.uri)
        return Path(unquote(parsed.path))


@dataclass
class ActivityGroup:
    title: str
    date: datetime
    activities: list[Activity]


def clean_actor_name(actor: str) -> str:
    actor = actor.removeprefix("application://")
    actor = actor.removesuffix(".desktop")
    return actor.replace("-", " ").title()
