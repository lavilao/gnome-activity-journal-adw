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