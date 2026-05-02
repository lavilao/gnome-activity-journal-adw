"""Activity data store and management."""

import logging
from datetime import datetime, timedelta
from typing import Optional, List
from dataclasses import dataclass, field

from gnome_journal.models import Activity, ActivityGroup, ActivityType, EventType
from gnome_journal.zeitgeist_client import ZeitgeistClient

logger = logging.getLogger(__name__)


@dataclass
class ActivityStore:
    """Store and manage activity data."""

    _activities: List[Activity] = field(default_factory=list)
    _zeitgeist: Optional[ZeitgeistClient] = field(default=None, repr=False)
    _loaded: bool = field(default=False, repr=False)

    @property
    def activities(self) -> list[Activity]:
        """Get all activities."""
        return self._activities

    @property
    def is_loaded(self) -> bool:
        """Check if data is loaded."""
        return self._loaded

    @property
    def zeitgeist(self) -> ZeitgeistClient:
        """Get Zeitgeist client."""
        if self._zeitgeist is None:
            self._zeitgeist = ZeitgeistClient()
        return self._zeitgeist

    def load(self, force: bool = False) -> bool:
        """Load activities from Zeitgeist."""
        if self._loaded and not force:
            return True

        if not self.zeitgeist.connect():
            logger.warning("Could not connect to Zeitgeist, using demo data")
            self._load_demo_data()
            self._loaded = True
            return True

        self._activities = self.zeitgeist.get_activities(limit=500)
        self._activities.sort(key=lambda a: a.timestamp, reverse=True)
        self._loaded = True
        logger.info(f"Loaded {len(self._activities)} activities")
        return True

    def _load_demo_data(self):
        """Load demo/sample activities when Zeitgeist unavailable."""
        from datetime import datetime, timedelta
        import os
        
        base_time = datetime.now()
        
        demos = [
            ("Documents/report.pdf", "file", "accessed"),
            ("Documents/notes.txt", "file", "modified"),
            (" Pictures/screenshot.png", "file", "created"),
            ("https://github.com", "web", "accessed"),
            ("https://gitlab.gnome.org", "web", "accessed"),
            ("Downloads/report.pdf", "file", "accessed"),
            ("Documents/todo.org", "file", "modified"),
        ]
        
        for i, (uri, act_type, event) in enumerate(demos):
            if act_type == "web":
                act = Activity(
                    id=f"demo-{i}",
                    activity_type=ActivityType.WEB,
                    title=uri.replace("https://", ""),
                    uri=uri,
                    timestamp=base_time - timedelta(hours=i*2),
                    event_type=EventType(event),
                )
            else:
                act = Activity(
                    id=f"demo-{i}",
                    activity_type=ActivityType.FILE,
                    title=os.path.basename(uri),
                    uri=uri if uri.startswith("/") else f"file://{os.path.expanduser('~')}/{uri.lstrip('/')}",
                    timestamp=base_time - timedelta(hours=i*2),
                    event_type=EventType(event),
                )
            self._activities.append(act)
        
        self._activities.sort(key=lambda a: a.timestamp, reverse=True)
        logger.info(f"Loaded {len(self._activities)} demo activities")

    def refresh(self) -> bool:
        """Refresh activities from Zeitgeist."""
        return self.load(force=True)

    def group_by_date(self) -> list[ActivityGroup]:
        """Group activities by date."""
        groups: dict[str, ActivityGroup] = {}

        for activity in self._activities:
            date_key = activity.timestamp.strftime("%Y-%m-%d")

            if date_key not in groups:
                groups[date_key] = ActivityGroup(
                    title=self._get_group_title(activity.timestamp),
                    date=activity.timestamp,
                    activities=[]
                )

            groups[date_key].activities.append(activity)

        result = list(groups.values())
        result.sort(key=lambda g: g.date, reverse=True)
        return result

    def _get_group_title(self, dt: datetime) -> str:
        """Get human-readable group title."""
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
        week_ago = now - timedelta(days=7)

        date_str = dt.strftime("%Y-%m-%d")

        if date_str == today:
            return "Today"
        elif date_str == yesterday:
            return "Yesterday"
        elif dt >= week_ago:
            return "This Week"
        elif dt.replace(day=1) == now.replace(day=1):
            return "This Month"
        else:
            return "Older"

    def filter(
        self,
        search_text: str = "",
        activity_types: Optional[list[ActivityType]] = None,
        tags: Optional[list[str]] = None,
    ) -> list[Activity]:
        """Filter activities."""
        results = self._activities

        if search_text:
            search = search_text.lower()
            results = [a for a in results if search in a.title.lower()]

        if activity_types:
            results = [a for a in results if a.activity_type in activity_types]

        if tags:
            results = [a for a in results if any(t in a.tags for t in tags)]

        return results

    def search(self, query: str) -> list[Activity]:
        """Search activities by text."""
        return self.filter(search_text=query)

    def get_by_id(self, activity_id: str) -> Optional[Activity]:
        """Get activity by ID."""
        for activity in self._activities:
            if activity.id == activity_id:
                return activity
        return None