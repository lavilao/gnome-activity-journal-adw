"""Activity detail sheet."""

import logging
import subprocess
from urllib.parse import urlparse
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw

from gnome_journal.models import Activity, ActivityType
from gnome_journal.tag_service import TagService

logger = logging.getLogger(__name__)


class ActivityDetailSheet(Adw.NavigationPage):
    """Detail sheet for single activity."""

    def __init__(self, activity: Activity, tag_service: TagService = None, **kwargs):
        super().__init__(**kwargs)

        self.activity = activity
        self.tag_service = tag_service or TagService()

        self.set_title(activity.title)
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

        open_btn = Gtk.Button(label="Open")
        open_btn.connect("clicked", self._on_open_clicked)

        folder_btn = Gtk.Button(label="Open Folder")
        folder_btn.connect("clicked", self._on_open_folder)

        actions.append(open_btn)
        actions.append(folder_btn)

        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        details.set_margin_top(24)
        details.set_margin_start(24)
        details.set_margin_end(24)

        uri_label = Gtk.Label(label="Location:")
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

    def _get_icon(self) -> Gtk.Image:
        """Get icon for activity."""
        icon_map = {
            ActivityType.FILE: "text-x-generic-symbolic",
            ActivityType.WEB: "web-symbolic",
            ActivityType.EMAIL: "mail-unread-symbolic",
            ActivityType.CONTACT: "x-office-contact-symbolic",
            ActivityType.APPLICATION: "application-x-executable-symbolic",
            ActivityType.UNKNOWN: "dialog-information-symbolic",
        }

        icon_name = icon_map.get(self.activity.activity_type, "dialog-information-symbolic")
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_icon_size(Gtk.IconSize(1))
        return icon

    def _on_open_clicked(self, button):
        """Open the activity."""
        try:
            subprocess.Popen(["xdg-open", self.activity.uri])
        except Exception as e:
            logger.error(f"Failed to open: {e}")

    def _on_open_folder(self, button):
        """Open containing folder."""
        import os

        if self.activity.uri.startswith("file://"):
            path = self.activity.uri[7:]
            folder = os.path.dirname(path)
            subprocess.Popen(["xdg-open", folder])