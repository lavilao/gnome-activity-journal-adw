"""Search and filter controls."""

import logging
import gi
gi.require_version('Gtk', '4.0')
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
        self._filter_button.set_icon_name("funnel-symbolic")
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