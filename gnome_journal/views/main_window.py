"""Main window with AdwNavigationSplitView."""

import logging
import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gio

from gnome_journal.activity_store import ActivityStore
from gnome_journal.tag_service import TagService

logger = logging.getLogger(__name__)


class MainWindow(Adw.ApplicationWindow):
    """Main application window."""

    def __init__(self, activity_store=None, tag_service=None, **kwargs):
        super().__init__(**kwargs)

        self.activity_store = activity_store or ActivityStore()
        self.tag_service = tag_service or TagService()

        self._setup_ui()
        self._load_data()
        
        # Set window properties
        self.set_title("Activity Journal")
        self.set_default_size(900, 600)

    def _setup_ui(self):
        """Setup the UI components."""
        # Header with window controls
        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        self.set_titlebar(header)
        
        split_view = Adw.NavigationSplitView()
        
        sidebar = self._create_sidebar()
        content = self._create_content()

        split_view.set_sidebar(sidebar)
        split_view.set_content(content)
        
        self.split_view = split_view
        self.set_content(split_view)

    def _create_sidebar(self) -> Adw.NavigationPage:
        """Create sidebar with date groups and tags."""
        sidebar = Adw.NavigationPage(title="Activity Journal")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_margin_top(12)
        box.set_margin_start(12)
        box.set_margin_end(12)

        search_entry = Gtk.SearchEntry()
        search_entry.set_placeholder_text("Search activities")
        search_entry.connect("search-changed", self._on_search_changed)
        box.append(search_entry)

        list_box = Gtk.ListBox()
        list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)

        date_groups = ["Today", "Yesterday", "This Week", "This Month", "Older"]
        for label in date_groups:
            row = Adw.ActionRow(title=label)
            icon = Gtk.Image.new_from_icon_name("view-list-symbolic")
            icon.set_icon_size(Gtk.IconSize(2))
            row.add_prefix(icon)
            row.set_activatable(True)
            list_box.append(row)

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(list_box)
        scrolled.set_vexpand(True)

        separator = Gtk.Separator()

        tags_label = Gtk.Label(label="Tags")
        tags_label.set_halign(Gtk.Align.START)
        tags_label.set_margin_top(12)
        tags_label.get_style_context().add_class("heading")

        box.append(scrolled)
        box.append(separator)

        sidebar.set_child(box)
        return sidebar

    def _create_content(self) -> Adw.NavigationPage:
        """Create main content area."""
        page = Adw.NavigationPage(title="Activities")

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar.set_margin_top(8)
        toolbar.set_margin_bottom(8)
        toolbar.set_margin_start(12)
        toolbar.set_margin_end(12)

        search_entry = Gtk.SearchEntry()
        search_entry.set_placeholder_text("Search activities...")
        search_entry.connect("search-changed", self._on_search_changed)
        search_entry.set_hexpand(True)

        filter_btn = Gtk.ToggleButton()
        filter_btn.set_icon_name("funnel symbol")
        filter_btn.set_tooltip_text("Filter")

        toolbar.append(search_entry)
        toolbar.append(filter_btn)

        toast_overlay = Adw.ToastOverlay()

        self._activity_list = Gtk.ListBox()
        self._activity_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self._activity_list.set_show_separators(True)

        scroll = Gtk.ScrolledWindow()
        scroll.set_child(self._activity_list)
        scroll.set_vexpand(True)

        status_label = Gtk.Label(label="No activities")
        status_label.set_halign(Gtk.Align.CENTER)
        status_label.set_valign(Gtk.Align.CENTER)
        status_label.set_opacity(0.5)
        status_label.set_margin_top(50)

        empty_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        empty_box.set_halign(Gtk.Align.CENTER)
        empty_box.set_valign(Gtk.Align.CENTER)
        empty_box.append(Gtk.Image.new_from_icon_name("activity-symbolic"))
        empty_box.get_last_child().set_icon_size(Gtk.IconSize(1))
        empty_box.append(Gtk.Label(label="No activities found"))
        empty_box.set_visible(False)
        self._empty_view = empty_box

        stack = Gtk.Stack()
        stack.add_named(scroll, "list")
        stack.add_named(empty_box, "empty")
        stack.set_visible_child_name("list")

        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.append(toolbar)
        main_box.append(stack)

        toast_overlay.set_child(main_box)
        page.set_child(toast_overlay)

        return page

    def _load_data(self):
        """Load activity data."""
        self.tag_service.load()
        loaded = self.activity_store.load()

        if not loaded:
            self._show_error("Could not connect to Zeitgeist")
            return

        self._refresh_list()
        logger.info("Data loaded")

    def _refresh_list(self):
        """Refresh the activity list."""
        while row := self._activity_list.get_first_child():
            self._activity_list.remove(row)

        groups = self.activity_store.group_by_date()

        for group in groups:
            header = Gtk.Label(label=group.title)
            header.set_halign(Gtk.Align.START)
            header.set_margin_start(12)
            header.set_margin_top(12)
            header.get_style_context().add_class("heading")
            self._activity_list.append(header)

            for activity in group.activities:
                row = self._create_activity_row(activity)
                self._activity_list.append(row)

        count = len(self.activity_store.activities)
        logger.info(f"Showing {count} activities")

    def _create_activity_row(self, activity):
        """Create a row for an activity."""
        row = Adw.ActionRow(
            title=activity.title,
            subtitle=activity.display_timestamp,
        )

        icon_map = {
            "file": "text-x-generic-symbolic",
            "web": "web-symbolic",
            "email": "mail-unread-symbolic",
            "contact": "x-office-contact-symbolic",
            "application": "application-x-executable-symbolic",
        }
        icon_name = icon_map.get(activity.activity_type.value, "dialog-information-symbolic")
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_icon_size(Gtk.IconSize(2))
        row.add_prefix(icon)

        return row

    def _on_search_changed(self, entry):
        """Handle search."""
        query = entry.get_text()
        if query:
            results = self.activity_store.search(query)
            print(f"Search: {len(results)} results for '{query}'")

    def _show_error(self, message: str):
        """Show error toast."""
        logger.error(message)

    def refresh(self):
        """Refresh activity data."""
        self.activity_store.refresh()
        self._load_data()