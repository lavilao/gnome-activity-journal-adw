#!/usr/bin/env python3
"""GNOME Activity Journal - Main entry point."""

import logging
import sys
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gio

from gnome_journal.activity_store import ActivityStore
from gnome_journal.tag_service import TagService
from gnome_journal.views.main_window import MainWindow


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
        window = MainWindow(
            activity_store=self.activity_store,
            tag_service=self.tag_service,
        )
        
        # Add header bar with window controls
        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        
        window.set_titlebar(header)
        window.set_title("Activity Journal")
        
        window.set_application(app)
        window.present()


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