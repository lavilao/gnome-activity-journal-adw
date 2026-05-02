"""Application object and command-line entry point."""

from __future__ import annotations

import logging
import sys
from importlib.resources import files

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gdk, Gio, Gtk

from gnome_journal.views.main_window import MainWindow

APP_ID = "org.gnome.Journal"


class JournalApplication(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self.on_activate)

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        self._load_css()

        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<primary>q"])

    def on_activate(self, _app: Adw.Application) -> None:
        window = self.props.active_window
        if window is None:
            window = MainWindow(application=self)
        window.present()

    def _load_css(self) -> None:
        provider = Gtk.CssProvider()
        css_path = files("gnome_journal.resources").joinpath("style.css")
        provider.load_from_path(str(css_path))
        display = Gdk.Display.get_default()
        if display is None:
            return
        Gtk.StyleContext.add_provider_for_display(
            display,
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    app = JournalApplication()
    return app.run(argv or sys.argv)
