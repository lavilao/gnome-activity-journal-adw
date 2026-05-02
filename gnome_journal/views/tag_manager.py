"""Placeholder for future tag management UI."""

from __future__ import annotations

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw


class TagManagerDialog(Adw.Window):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.set_title("Tags")
