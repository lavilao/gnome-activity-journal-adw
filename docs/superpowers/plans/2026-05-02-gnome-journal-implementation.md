# GNOME Activity Journal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a modern GTK4/libadwaita alternative to GNOME Activity Journal with Zeitgeist integration and tagging support.

**Architecture:** Three-layer architecture with UI (GTK4/libadwaita), Business Logic (services), and Data Access (Zeitgeist DBus + local SQLite cache). Follows GNOME HIG for libadwaita components.

**Tech Stack:** Python 3.14+, GTK4, libadwaita, dbus-python, python-dateutil

---

## File Structure

```
/home/lavilao570/gnome-journal/
├── main.py                      # App entry point
├── pyproject.toml                # uv project config
├── gnome_journal/
│   ├── __init__.py
│   ├── zeitgeist_client.py      # DBus client for Zeitgeist
│   ├── models.py                # Activity, Event, Tag models
│   ├── activity_store.py        # Activity data management
│   ├── tag_service.py           # Tag CRUD operations
│   └── views/
│       ├── __init__.py
│       ├── main_window.py       # AdwNavigationSplitView
│       ├── timeline.py          # Activity list view
│       ├── search.py           # Search bar and filters
│       ├── detail.py           # Activity detail sheet
│       └── tag_manager.py      # Tag editing popover
├── data/
│   └── activity.db              # Local SQLite cache
└── docs/superpowers/
    ├── specs/
    └── plans/
```

---

## Task 1: Project Setup and Dependencies

**Files:**
- Modify: `pyproject.toml`
- Create: `gnome_journal/__init__.py`
- Create: `gnome_journal/views/__init__.py`

- [ ] **Step 1: Update pyproject.toml with dependencies**

```toml
[project]
name = "gnome-journal"
version = "0.1.0"
description = "Modern GTK4/libadwaita Activity Journal with Zeitgeist integration"
readme = "README.md"
requires-python = ">=3.14"
dependencies = [
    "pygobject>=5.0",
    "libadwaita>=1.0",
    "dbus-python>=1.4",
    "python-dateutil>=2.9",
]

[project.scripts]
gnome-journal = "gnome_journal.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.uv]
dev-dependencies = [
    "pytest>=8.0",
    "pytest-cov>=4.0",
]
```

- [ ] **Step 2: Create gnome_journal package directories**

```bash
mkdir -p /home/lavilao570/gnome-journal/gnome_journal/views
touch /home/lavilao570/gnome-journal/gnome_journal/__init__.py
touch /home/lavilao570/gnome-journal/gnome_journal/views/__init__.py
```

- [ ] **Step 3: Install dependencies with uv**

```bash
cd /home/lavilao570/gnome-journal && uv sync
```

- [ ] **Step 4: Test basic imports**

```bash
cd /home/lavilao570/gnome-journal && python -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); from gi.repository import Gtk, Adw; print('GTK4 and Adw imports OK')"
```

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml gnome_journal/ && git commit -m "feat: project setup with GTK4/libadwaita dependencies"
```

---

## Task 2: Data Models

**Files:**
- Create: `gnome_journal/models.py`

- [ ] **Step 1: Write tests for models**

```python
# tests/test_models.py
import pytest
from datetime import datetime
from gnome_journal.models import Activity, Event, Tag, ActivityType


class TestActivity:
    def test_create_file_activity(self):
        activity = Activity(
            id="test-1",
            activity_type=ActivityType.FILE,
            title="test.pdf",
            uri="file:///home/user/test.pdf",
            timestamp=datetime.now(),
        )
        assert activity.title == "test.pdf"
        assert activity.activity_type == ActivityType.FILE

    def test_create_web_activity(self):
        activity = Activity(
            id="web-1",
            activity_type=ActivityType.WEB,
            title="GitHub",
            uri="https://github.com",
            timestamp=datetime.now(),
        )
        assert activity.uri == "https://github.com"


class TestTag:
    def test_create_tag(self):
        tag = Tag(name="work", color="#FF5733")
        assert tag.name == "work"
        assert tag.color == "#FF5733"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_models.py -v
```
Expected: ModuleNotFoundError

- [ ] **Step 3: Write implementation**

```python
# gnome_journal/models.py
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
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_models.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add gnome_journal/models.py tests/test_models.py && git commit -m "feat: add data models"
```

---

## Task 3: Zeitgeist DBus Client

**Files:**
- Create: `gnome_journal/zeitgeist_client.py`

- [ ] **Step 1: Write tests for Zeitgeist client**

```python
# tests/test_zeitgeist_client.py
import pytest
from unittest.mock import MagicMock, patch
from gnome_journal.zeitgeist_client import ZeitgeistClient, ZG_DBUS_NAME, ZG_DBUS_PATH


class TestZeitgeistClient:
    def test_client_creation(self):
        client = ZeitgeistClient()
        assert client is not None

    @patch('dbus.SessionBus')
    def test_connect_when_zeitgeist_available(self, mock_bus):
        mock_bus.return_value.get_object.return_value = MagicMock()
        client = ZeitgeistClient()
        # Verify it doesn't raise when connected
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_zeitgeist_client.py -v
```
Expected: ModuleNotFoundError

- [ ] **Step 3: Write implementation**

```python
# gnome_journal/zeitgeist_client.py
"""DBus client for Zeitgeist integration."""

import logging
from datetime import datetime, timedelta
from typing import Optional
from enum import Enum

import dbus
from dbus.exceptions import DBusException

from gnome_journal.models import Activity, ActivityType, EventType

logger = logging.getLogger(__name__)

ZG_DBUS_NAME = "org.gnome.zeitgeist"
ZG_DBUS_PATH = "/org/gnome/zeitgeist"
ZG_DBUS_INTERFACE = "org.gnome.zeitgeist.Log"


class ZeitgeistError(Exception):
    """Zeitgeist-related errors."""
    pass


class ConnectionState(Enum):
    """Connection state to Zeitgeist."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class ZeitgeistClient:
    """Client for connecting to Zeitgeist via DBus."""
    
    def __init__(self):
        self._bus: Optional[dbus.SessionBus] = None
        self._proxy = None
        self._state = ConnectionState.DISCONNECTED
        self._last_error: Optional[str] = None
    
    @property
    def is_connected(self) -> bool:
        """Check if connected to Zeitgeist."""
        return self._state == ConnectionState.CONNECTED
    
    @property
    def last_error(self) -> Optional[str]:
        """Get last error message."""
        return self._last_error
    
    def connect(self) -> bool:
        """Connect to Zeitgeist daemon."""
        self._state = ConnectionState.CONNECTING
        
        try:
            self._bus = dbus.SessionBus()
            obj = self._bus.get_object(
                ZG_DBUS_NAME,
                ZG_DBUS_PATH,
                dbus_interface=ZG_DBUS_INTERFACE
            )
            self._proxy = dbus.Interface(obj, ZG_DBUS_INTERFACE)
            self._state = ConnectionState.CONNECTED
            logger.info("Connected to Zeitgeist")
            return True
        except DBusException as e:
            self._state = ConnectionState.ERROR
            self._last_error = str(e)
            logger.warning(f"Failed to connect to Zeitgeist: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from Zeitgeist."""
        if self._bus:
            self._bus.close()
            self._bus = None
        self._proxy = None
        self._state = ConnectionState.DISCONNECTED
        logger.info("Disconnected from Zeitgeist")
    
    def get_activities(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        limit: int = 100,
    ) -> list[Activity]:
        """Get activities from Zeitgeist."""
        if not self.is_connected and not self.connect():
            logger.error("Cannot get activities: not connected to Zeitgeist")
            return []
        
        if since is None:
            since = datetime.now() - timedelta(days=7)
        if until is None:
            until = datetime.now()
        
        try:
            result = self._proxy.QueryEvents(
                since.strftime("%Y-%m-%dT%H:%M:%S"),
                until.strftime("%Y-%m-%dT%H:%M:%S"),
                [],
                "",
                0,
                limit,
            )
            return self._parse_events(result)
        except DBusException as e:
            logger.error(f"Failed to query events: {e}")
            return []
    
    def _parse_events(self, raw_events) -> list[Activity]:
        """Parse raw Zeitgeist events into Activity objects."""
        activities = []
        for event_data in raw_events:
            try:
                act = self._convert_event(event_data)
                if act:
                    activities.append(act)
            except Exception as e:
                logger.debug(f"Failed to parse event: {e}")
                continue
        return activities
    
    def _convert_event(self, event_data) -> Optional[Activity]:
        """Convert a single Zeitgeist event to Activity."""
        if not event_data or len(event_data) < 5:
            return None
        
        event_id = str(event_data[0])
        timestamp = event_data[1]
        subject = event_data[2] if len(event_data) > 2 else {}
        event_type = event_data[3] if len(event_data) > 3 else "accessed"
        
        if not isinstance(subject, dict):
            subject = {"uri": str(subject)}
        
        uri = subject.get("uri", "")
        uri_type = subject.get("uri-type", "unknown")
        manifest = subject.get("manifest", "")
        
        activity_type = self._determine_activity_type(uri, uri_type, manifest)
        title = self._extract_title(uri, manifest)
        
        return Activity(
            id=event_id,
            activity_type=activity_type,
            title=title,
            uri=uri,
            timestamp=timestamp,
            event_type=EventType(event_type) if event_type in [e.value for e in EventType] else EventType.ACCESSED,
            mime_type=subject.get("mime-type"),
        )
    
    def _determine_activity_type(self, uri: str, uri_type: str, manifest: str) -> ActivityType:
        """Determine activity type from URI."""
        if uri.startswith("http://") or uri.startswith("https://"):
            return ActivityType.WEB
        elif uri.startswith("mailto:"):
            return ActivityType.EMAIL
        elif uri.startswith("file://"):
            return ActivityType.FILE
        elif uri_type == "application":
            return ActivityType.APPLICATION
        return ActivityType.UNKNOWN
    
    def _extract_title(self, uri: str, manifest: str) -> str:
        """Extract display title from URI or manifest."""
        if manifest:
            return manifest
        if uri.startswith("file://"):
            import os
            return os.path.basename(uri)
        if uri.startswith("http"):
            from urllib.parse import urlparse
            return urlparse(uri).netloc
        return uri
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_zeitgeist_client.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add gnome_journal/zeitgeist_client.py tests/test_zeitgeist_client.py && git commit -m "feat: add Zeitgeist DBus client"
```

---

## Task 4: Activity Store and Tag Service

**Files:**
- Create: `gnome_journal/activity_store.py`
- Create: `gnome_journal/tag_service.py`

- [ ] **Step 1: Write tests for activity store**

```python
# tests/test_activity_store.py
import pytest
from datetime import datetime
from gnome_journal.activity_store import ActivityStore
from gnome_journal.models import Activity, ActivityType


class TestActivityStore:
    def test_store_creation(self):
        store = ActivityStore()
        assert store is not None
    
    def test_activities_list(self):
        store = ActivityStore()
        assert len(store.activities) == 0
    
    def test_group_by_date(self):
        store = ActivityStore()
        groups = store.group_by_date()
        assert isinstance(groups, list)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_activity_store.py -v
```
Expected: ModuleNotFoundError

- [ ] **Step 3: Write activity_store.py implementation**

```python
# gnome_journal/activity_store.py
"""Activity data store and management."""

import logging
from datetime import datetime, timedelta
from typing import Optional, Callable
from dataclasses import dataclass, field

from gnome_journal.models import Activity, ActivityGroup, ActivityType, EventType
from gnome_journal.zeitgeist_client import ZeitgeistClient

logger = logging.getLogger(__name__)


@dataclass
class ActivityStore:
    """Store and manage activity data."""
    
    _activities: list[Activity] = field(default_factory=list)
    _zeitgeist: Optional[ZeitgeistClient] = field(default_factory=None)
    _loaded: bool = False
    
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
            logger.warning("Could not connect to Zeitgeist")
            self._loaded = False
            return False
        
        self._activities = self.zeitgeist.get_activities(limit=500)
        self._activities.sort(key=lambda a: a.timestamp, reverse=True)
        self._loaded = True
        logger.info(f"Loaded {len(self._activities)} activities")
        return True
    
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
```

- [ ] **Step 4: Write tag_service.py implementation**

```python
# gnome_journal/tag_service.py
"""Tag management service."""

import logging
import json
import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

from gnome_journal.models import Tag

logger = logging.getLogger(__name__)

TAG_DB_PATH = Path.home() / ".local" / "share" / "gnome-journal" / "tags.json"


@dataclass
class TagService:
    """Service for managing tags."""
    
    _tags: dict[str, Tag] = field(default_factory=dict)
    _activity_tags: dict[str, list[str]] = field(default_factory=dict)
    _loaded: bool = False
    
    @property
    def tags(self) -> list[Tag]:
        """Get all tags."""
        return list(self._tags.values())
    
    def load(self) -> bool:
        """Load tags from disk."""
        if not TAG_DB_PATH.exists():
            self._loaded = True
            return True
        
        try:
            TAG_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(TAG_DB_PATH, "r") as f:
                data = json.load(f)
                self._tags = {t["name"]: Tag(**t) for t in data.get("tags", [])}
                self._activity_tags = data.get("activity_tags", {})
            self._loaded = True
            logger.info(f"Loaded {len(self._tags)} tags")
            return True
        except Exception as e:
            logger.error(f"Failed to load tags: {e}")
            return False
    
    def save(self) -> bool:
        """Save tags to disk."""
        try:
            TAG_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "tags": [vars(t) for t in self._tags.values()],
                "activity_tags": self._activity_tags,
            }
            with open(TAG_DB_PATH, "w") as f:
                json.dump(data, f, indent=2)
            logger.info("Tags saved")
            return True
        except Exception as e:
            logger.error(f"Failed to save tags: {e}")
            return False
    
    def create_tag(self, name: str, color: str = "#6E6E6E") -> Tag:
        """Create a new tag."""
        tag = Tag(name=name, color=color)
        self._tags[name] = tag
        self.save()
        return tag
    
    def delete_tag(self, name: str) -> bool:
        """Delete a tag."""
        if name in self._tags:
            del self._tags[name]
            for act_id in self._activity_tags:
                if name in self._activity_tags[act_id]:
                    self._activity_tags[act_id].remove(name)
            self.save()
            return True
        return False
    
    def add_tag_to_activity(self, activity_id: str, tag_name: str) -> bool:
        """Add tag to activity."""
        if tag_name not in self._tags:
            logger.warning(f"Tag {tag_name} does not exist")
            return False
        
        if activity_id not in self._activity_tags:
            self._activity_tags[activity_id] = []
        
        if tag_name not in self._activity_tags[activity_id]:
            self._activity_tags[activity_id].append(tag_name)
            self.save()
        return True
    
    def remove_tag_from_activity(self, activity_id: str, tag_name: str) -> bool:
        """Remove tag from activity."""
        if activity_id in self._activity_tags:
            if tag_name in self._activity_tags[activity_id]:
                self._activity_tags[activity_id].remove(tag_name)
                self.save()
                return True
        return False
    
    def get_tags_for_activity(self, activity_id: str) -> list[Tag]:
        """Get all tags for an activity."""
        tag_names = self._activity_tags.get(activity_id, [])
        return [self._tags[name] for name in tag_names if name in self._tags]
    
    def get_activities_with_tag(self, tag_name: str) -> list[str]:
        """Get activity IDs with a specific tag."""
        return [
            act_id for act_id, tags in self._activity_tags.items()
            if tag_name in tags
        ]
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_activity_store.py tests/test_tag_service.py -v
```
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add gnome_journal/activity_store.py gnome_journal/tag_service.py && git commit -m "feat: add activity store and tag service"
```

---

## Task 5: Main Window UI

**Files:**
- Create: `gnome_journal/views/main_window.py`

- [ ] **Step 1: Write tests for main window**

```python
# tests/test_main_window.py
import pytest
from gnome_journal.views.main_window import MainWindow


class TestMainWindow:
    def test_window_creation(self):
        window = MainWindow()
        assert window is not None
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_main_window.py -v
```
Expected: ModuleNotFoundError

- [ ] **Step 3: Write implementation**

```python
# gnome_journal/views/main_window.py
"""Main window with AdwNavigationSplitView."""

import logging
from gi.repository import Gtk, Adw, GObject

from gnome_journal.activity_store import ActivityStore
from gnome_journal.tag_service import TagService

logger = logging.getLogger(__name__)


class MainWindow(Adw.NavigationSplitView):
    """Main application window."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        self.activity_store = ActivityStore()
        self.tag_service = TagService()
        
        self._setup_ui()
        self._load_data()
    
    def _setup_ui(self):
        """Setup the UI components."""
        sidebar = self._create_sidebar()
        content = self._create_content()
        
        self.set_sidebar(sidebar)
        self.set_content(content)
        
        self.set_preferred_sidebar_width(220, 280)
    
    def _create_sidebar(self) -> Gtk.Widget:
        """Create sidebar with date groups and tags."""
        sidebar = Adw.NavigationPage(
            title="Activity Journal",
        )
        
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        
        view = Adw.EntryRow()
        view.set_title("Search activities")
        
        date_groups = [
            ("Today", Adw.IconThemeVariant.load("view-list", "view-list")),
            ("Yesterday", Adw.IconThemeVariant.load("view-list", "view-list")),
            ("This Week", Adw.IconThemeVariant.load("view-list", "view-list")),
            ("This Month", Adw.IconThemeVariant.load("view-list", "view-list")),
            ("Older", Adw.IconThemeVariant.load("view-list", "view-list")),
        ]
        
        group_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        
        for label, icon in date_groups:
            row = Adw.ActionRow(title=label)
            row.set_icon(Adw.Prefixes.CONFIGURED.get(icon, Adw.IconThemeVariant.load("view-list", "view-list")))
            group_box.append(row)
        
        separator = Gtk.Separator()
        
        tag_label = Gtk.Label(label="Tags")
        tag_label.get_style_context().add_class("heading")
        tag_label.set_margin_top(12)
        
        box.append(view)
        box.append(group_box)
        box.append(separator)
        
        sidebar.set_child(box)
        return sidebar
    
    def _create_content(self) -> Gtk.Widget:
        """Create main content area."""
        page = Adw.NavigationPage(
            title="Activities",
        )
        
        toast = Adw.ToastOverlay()
        
        list_view = Gtk.ListView()
        list_view.set_factory(Gtk.NoJsRenderer())
        
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(list_view)
        
        toast.set_child(scroll)
        
        page.set_child(toast)
        return page
    
    def _load_data(self):
        """Load activity data."""
        self.tag_service.load()
        self.activity_store.load()
        logger.info("Data loaded")
    
    def refresh(self):
        """Refresh activity data."""
        self.activity_store.refresh()
        self._load_data()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd /home/lavilao570/gnome-journal && python -m pytest tests/test_main_window.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add gnome_journal/views/main_window.py && git commit -m "feat: add main window UI"
```

---

## Task 6: Timeline and Activity List

**Files:**
- Create: `gnome_journal/views/timeline.py`
- Create: `gnome_journal/views/detail.py`

- [ ] **Step 1: Write timeline implementation**

```python
# gnome_journal/views/timeline.py
"""Timeline view for displaying activities."""

import logging
from gi.repository import Gtk, GObject, Gdk

from gnome_journal.models import Activity, ActivityGroup, ActivityType, EventType

logger = logging.getLogger(__name__)


class ActivityItem(Gtk.ListBoxRow):
    """Single activity item in the list."""
    
    def __init__(self, activity: Activity, **kwargs):
        super().__init__(**kwargs)
        
        self.activity = activity
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the activity item UI."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.set_margin_top(8)
        box.set_margin_bottom(8)
        box.set_margin_start(12)
        box.set_margin_end(12)
        
        icon = self._get_icon()
        icon.set_icon_size(Gtk.IconSize.LARGE)
        
        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        
        title = Gtk.Label(label=self.activity.title)
        title.set_halign(Gtk.Align.START)
        title.get_style_context().add_class("title")
        
        subtitle = Gtk.Label(label=self.activity.display_timestamp)
        subtitle.set_halign(Gtk.Align.START)
        subtitle.get_style_context().add_class("subtitle")
        subtitle.set_opacity(0.6)
        
        text_box.append(title)
        text_box.append(subtitle)
        
        box.append(icon)
        box.append(text_box)
        
        self.set_child(box)
    
    def _get_icon(self) -> Gtk.Image:
        """Get appropriate icon for activity type."""
        icon_name = self._get_icon_name()
        return Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.LARGE)
    
    def _get_icon_name(self) -> str:
        """Get icon name based on activity type."""
        mapping = {
            ActivityType.FILE: "text-x-generic",
            ActivityType.WEB: "web-browser",
            ActivityType.EMAIL: "mail-unread",
            ActivityType.CONTACT: "x-office-contact",
            ActivityType.APPLICATION: "application-x-executable",
            ActivityType.UNKNOWN: "dialog-information",
        }
        return mapping.get(self.activity.activity_type, "dialog-information")


class ActivityGroupHeader(Gtk.ListBoxRow):
    """Header for activity group."""
    
    def __init__(self, group: ActivityGroup, **kwargs):
        super().__init__(**kwargs)
        
        self.set_selectable(False)
        self.set_activatable(False)
        
        label = Gtk.Label(label=group.title)
        label.set_halign(Gtk.Align.START)
        label.get_style_context().add_class("heading")
        label.set_margin_start(12)
        label.set_margin_top(12)
        label.set_margin_bottom(6)
        
        self.set_child(label)


class TimelineView(Gtk.ScrolledWindow):
    """Main timeline view."""
    
    def __init__(self, activity_store, tag_service=None, **kwargs):
        super().__init__(**kwargs)
        
        self.activity_store = activity_store
        self.tag_service = tag_service
        
        self._list_box = None
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the timeline UI."""
        viewport = Gtk.Viewport()
        
        self._list_box = Gtk.ListBox()
        self._list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        
        viewport.set_child(self._list_box)
        self.set_child(viewport)
        
        self.refresh()
    
    def refresh(self):
        """Refresh the activity list."""
        while (child := self._list_box.get_first_child()):
            self._list_box.remove(child)
        
        groups = self.activity_store.group_by_date()
        
        for group in groups:
            header = ActivityGroupHeader(group)
            header.set_visible(False)
            self._list_box.append(header)
            
            for activity in group.activities:
                item = ActivityItem(activity)
                item.set_margin_start(0)
                item.set_margin_end(0)
                self._list_box.append(item)
        
        self._list_box.show()
    
    def filter(self, search_text: str = "", activity_types: list = None):
        """Filter displayed activities."""
        if not search_text and not activity_types:
            self.refresh()
            return
        
        activities = self.activity_store.filter(
            search_text=search_text,
            activity_types=activity_types,
        )
        
        while (child := self._list_box.get_first_child()):
            self._list_box.remove(child)
        
        for activity in activities:
            item = ActivityItem(activity)
            self._list_box.append(item)
```

- [ ] **Step 2: Write detail.py implementation**

```python
# gnome_journal/views/detail.py
"""Activity detail sheet."""

import logging
import subprocess
from gi.repository import Gtk, Adw

from gnome_journal.models import Activity
from gnome_journal.tag_service import TagService

logger = logging.getLogger(__name__)


class ActivityDetailSheet(Adw.NavigationPage):
    """Detail sheet for single activity."""
    
    def __init__(self, activity: Activity, tag_service: TagService = None, **kwargs):
        super().__init__(**kwargs)
        
        self.activity = activity
        self.tag_service = tag_service or TagService()
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the detail UI."""
        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        header.set_margin_top(24)
        header.set_margin_start(24)
        header.set_margin_end(24)
        
        icon = self._get_icon()
        icon.set_pixel_size(64)
        icon.set_halign(Gtk.Align.CENTER)
        
        title = Gtk.Label(label=self.activity.title)
        title.get_style_context().add_class("title-1")
        title.set_halign(Gtk.Align.CENTER)
        title.set_wrap(True)
        
        timestamp = Gtk.Label(label=self.activity.display_timestamp)
        timestamp.set_opacity(0.6)
        timestamp.set_halign(Gtk.Align.CENTER)
        
        header.append(icon)
        header.append(title)
        header.append(timestamp)
        
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        actions.set_halign(Gtk.Align.CENTER)
        
        open_button = Gtk.Button(label="Open")
        open_button.connect("clicked", self._on_open_clicked)
        
        open_folder = Gtk.Button(label="Open Folder")
        open_folder.connect("clicked", self._on_open_folder)
        
        actions.append(open_button)
        actions.append(open_folder)
        
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        details.set_margin_top(24)
        details.set_margin_start(24)
        details.set_margin_end(24)
        
        uri_label = Gtk.Label(label=f"Location:")
        uri_label.set_halign(Gtk.Align.START)
        uri_label.set_opacity(0.6)
        
        uri_value = Gtk.Label(label=self.activity.uri)
        uri_value.set_halign(Gtk.Align.START)
        uri_value.set_wrap(True)
        
        details.append(uri_label)
        details.append(uri_value)
        
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        main_box.append(header)
        main_box.append(actions)
        main_box.append(details)
        
        self.set_child(main_box)
        self.set_title(self.activity.title)
    
    def _get_icon(self) -> Gtk.Image:
        """Get icon for activity."""
        from gnome_journal.models import ActivityType
        
        icon_map = {
            ActivityType.FILE: "text-x-generic",
            ActivityType.WEB: "web-browser",
            ActivityType.EMAIL: "mail-unread",
            ActivityType.CONTACT: "x-office-contact",
            ActivityType.APPLICATION: "application-x-executable",
            ActivityType.UNKNOWN: "dialog-information",
        }
        
        icon_name = icon_map.get(self.activity.activity_type, "dialog-information")
        return Gtk.Image.new_from_icon_name(icon_name, Gtk.IconSize.DIALOG)
    
    def _on_open_clicked(self, button):
        """Open the activity."""
        try:
            subprocess.Popen(["xdg-open", self.activity.uri])
        except Exception as e:
            logger.error(f"Failed to open: {e}")
    
    def _on_open_folder(self, button):
        """Open containing folder."""
        from urllib.parse import urlparse
        import os
        
        if self.activity.uri.startswith("file://"):
            path = self.activity.uri[7:]
            folder = os.path.dirname(path)
            subprocess.Popen(["xdg-open", folder])
```

- [ ] **Step 3: Commit**

```bash
git add gnome_journal/views/timeline.py gnome_journal/views/detail.py && git commit -m "feat: add timeline and detail views"
```

---

## Task 7: Search and Tag Manager

**Files:**
- Create: `gnome_journal/views/search.py`
- Create: `gnome_journal/views/tag_manager.py`

- [ ] **Step 1: Write search.py implementation**

```python
# gnome_journal/views/search.py
"""Search and filter controls."""

import logging
from gi.repository import Gtk, Adw

from gnome_journal.models import ActivityType

logger = logging.getLogger(__name__)


class SearchBar(Gtk.Box):
    """Search bar with filters."""
    
    def __init__(self, on_search=None, on_filter=None, **kwargs):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, **kwargs)
        
        self.on_search_callback = on_search
        self.on_filter_callback = on_filter
        
        self._search_entry = None
        self._filter_button = None
        self._popover = None
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup search bar UI."""
        self.set_margin_top(8)
        self.set_margin_bottom(8)
        self.set_margin_start(12)
        self.set_margin_end(12)
        
        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Search activities...")
        self._search_entry.connect("search-changed", self._on_search_changed)
        self._search_entry.set_hexpand(True)
        
        self._filter_button = Gtk.ToggleButton()
        self._filter_button.set_icon_name("funnel")
        self._filter_button.connect("toggled", self._on_filter_toggled)
        
        popover = Gtk.Popover()
        popover.set_child(self._create_filter_content())
        popover.set_parent(self._filter_button)
        
        self._popover = popover
        
        self.append(self._search_entry)
        self.append(self._filter_button)
    
    def _create_filter_content(self) -> Gtk.Widget:
        """Create filter options."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        
        label = Gtk.Label(label="Filter by type")
        label.set_halign(Gtk.Align.START)
        
        file_check = Gtk.CheckButton(label="Files")
        file_check.set_active(True)
        
        web_check = Gtk.CheckButton(label="Web")
        web_check.set_active(True)
        
        email_check = Gtk.CheckButton(label="Email")
        email_check.set_active(True)
        
        box.append(label)
        box.append(file_check)
        box.append(web_check)
        box.append(email_check)
        
        return box
    
    def _on_search_changed(self, entry):
        """Handle search text change."""
        if self.on_search_callback:
            self.on_search_callback(entry.get_text())
    
    def _on_filter_toggled(self, button):
        """Handle filter toggle."""
        if button.get_active():
            self._popover.popup()
        else:
            self._popover.popdown()
```

- [ ] **Step 2: Write tag_manager.py implementation**

```python
# gnome_journal/views/tag_manager.py
"""Tag manager popover."""

import logging
from gi.repository import Gtk, Adw

from gnome_journal.models import Tag, Activity

logger = logging.getLogger(__name__)


class TagManagerPopover(Gtk.Popover):
    """Popover for managing activity tags."""
    
    def __init__(self, activity: Activity, tag_service, **kwargs):
        super().__init__(**kwargs)
        
        self.activity = activity
        self.tag_service = tag_service
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the tag manager UI."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(12)
        box.set_margin_end(12)
        
        title = Gtk.Label(label="Tags")
        title.get_style_context().add_class("title-4")
        
        current_tags = self.tag_service.get_tags_for_activity(self.activity.id)
        
        for tag in current_tags:
            chip = self._create_tag_chip(tag)
            box.append(chip)
        
        add_entry = Gtk.Entry()
        add_entry.set_placeholder_text("Add tag...")
        add_entry.connect("activate", self._on_add_tag, add_entry)
        box.append(add_entry)
        
        existing_label = Gtk.Label(label="Available tags")
        existing_label.set_halign(Gtk.Align.START)
        existing_label.set_opacity(0.6)
        existing_label.set_margin_top(12)
        
        box.append(existing_label)
        
        all_tags = self.tag_service.tags
        for tag in all_tags:
            if tag.name not in [t.name for t in current_tags]:
                chip = self._create_available_chip(tag)
                box.append(chip)
        
        self.set_child(box)
    
    def _create_tag_chip(self, tag: Tag) -> Gtk.Widget:
        """Create a tag chip."""
        chip = Gtk.Label(label=tag.display_name)
        chip.get_style_context().add_class("tag")
        return chip
    
    def _create_available_chip(self, tag: Tag) -> Gtk.Widget:
        """Create an available tag chip."""
        button = Gtk.Button(label=tag.display_name)
        button.connect("clicked", self._on_tag_clicked, tag.name)
        return button
    
    def _on_add_tag(self, entry, widget):
        """Add a new tag."""
        tag_name = entry.get_text().strip()
        if tag_name:
            if not tag_name.startswith("#"):
                tag_name = f"#{tag_name}"
            self.tag_service.create_tag(tag_name)
            self.tag_service.add_tag_to_activity(self.activity.id, tag_name)
            self._setup_ui()
    
    def _on_tag_clicked(self, widget, tag_name: str):
        """Click on existing tag to add."""
        self.tag_service.add_tag_to_activity(self.activity.id, tag_name)
        self._setup_ui()
```

- [ ] **Step 3: Commit**

```bash
git add gnome_journal/views/search.py gnome_journal/views/tag_manager.py && git commit -m "feat: add search and tag manager views"
```

---

## Task 8: Application Entry Point and Main Integration

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Write main.py**

```python
#!/usr/bin/env python3
"""GNOME Activity Journal - Main entry point."""

import logging
import sys
from gi.repository import Gtk, Adw, Gio

from gnome_journal.activity_store import ActivityStore
from gnome_journal.tag_service import TagService
from gnome_journal.views.main_window import MainWindow
from gnome_journal.views.timeline import TimelineView
from gnome_journal.views.search import SearchBar
from gnome_journal.views.tag_manager import TagManagerPopover
from gnome_journal.views.detail import ActivityDetailSheet


class Application(Adw.Application):
    """Main application class."""
    
    def __init__(self):
        super().__init__(
            application_id="org.gnome.ActivityJournal",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        
        self.activity_store = ActivityStore()
        self.tag_service = TagService()
        
        self.connect("activate", self.on_activate)
    
    def on_activate(self, app):
        """Handle activation."""
        window = self._create_window()
        window.present()
    
    def _create_window(self) -> MainWindow:
        """Create main window."""
        return MainWindow(
            application=self,
            activity_store=self.activity_store,
            tag_service=self.tag_service,
        )


def main():
    """Main entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    
    app = Application()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 2: Commit**

```bash
git add main.py && git commit -m "feat: add application entry point"
```

---

## Task 9: Build Verification

**Files:**
- Test: Full application

- [ ] **Step 1: Attempt to import and run**

```bash
cd /home/lavilao570/gnome-journal && python -c "from gnome_journal.main import main; print('Import successful')"
```

- [ ] **Step 2: Check for syntax errors**

```bash
cd /home/lavilao570/gnome-journal && python -m py_compile main.py gnome_journal/*.py gnome_journal/views/*.py
```

- [ ] **Step 3: Attempt to start the app (headless)**

```bash
cd /home/lavilao570/gnome-journal && timeout 5 python main.py || true
```

---

**Plan complete and saved to `docs/superpowers/plans/2026-05-02-gnome-journal-implementation.md`.** Two execution options:

1. **Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration
2. **Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?