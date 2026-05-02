"""Tag manager popover."""

import logging
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk

from gnome_journal.models import Tag, Activity
from gnome_journal.tag_service import TagService

logger = logging.getLogger(__name__)


class TagManagerPopover(Gtk.Popover):
    """Popover for managing activity tags."""

    def __init__(self, activity: Activity, tag_service: TagService, **kwargs):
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
        chip.get_style_context().add_class("chip")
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