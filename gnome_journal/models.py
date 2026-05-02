"""Data models for GNOME Activity Journal."""

from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional


class ActivityType(Enum):
    """Types of activities tracked by Zeitgeist."""
    FILE = "file"
    WEB = "web"
    EMAIL = "email"
    CONTACT = "contact"
    APPLICATION = "application"
    UNKNOWN = "unknown"


class EventType(Enum):
    """Types of events recorded by Zeitgeist."""
    ACCESSED = "accessed"
    CREATED = "created"
    MODIFIED = "modified"
    DELETED = "deleted"
    MOVED = "moved"


@dataclass
class Activity:
    """Represents a single activity entry."""
    id: str
    activity_type: ActivityType
    title: str
    uri: str
    timestamp: datetime
    event_type: EventType = EventType.ACCESSED
    app_name: Optional[str] = None
    mime_type: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    @property
    def display_timestamp(self) -> str:
        """Format timestamp for display."""
        now = datetime.now()
        diff = now - self.timestamp

        if diff.total_seconds() < 60:
            return "Just now"
        elif diff.total_seconds() < 3600:
            mins = int(diff.total_seconds() / 60)
            return f"{mins} minute{'s' if mins > 1 else ''} ago"
        elif diff.days == 0:
            return self.timestamp.strftime("%I:%M %p")
        elif diff.days == 1:
            return "Yesterday"
        elif diff.days < 7:
            return self.timestamp.strftime("%A")
        else:
            return self.timestamp.strftime("%B %d, %Y")


@dataclass
class Tag:
    """Represents a tag that can be applied to activities."""
    id: Optional[str] = None
    name: str = ""
    color: str = "#6E6E6E"
    activity_ids: list[str] = field(default_factory=list)

    @property
    def display_name(self) -> str:
        """Return name with # prefix for display."""
        if self.name.startswith("#"):
            return self.name
        return f"#{self.name}"


@dataclass
class ActivityGroup:
    """Groups activities by time period."""
    title: str
    date: datetime
    activities: list[Activity] = field(default_factory=list)