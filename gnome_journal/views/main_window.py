"""Main GTK4/libadwaita window."""

from __future__ import annotations

import subprocess

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gio, Gtk

from gnome_journal.activity_store import ActivityStore
from gnome_journal.models import Activity, ActivityType
from gnome_journal.views.preview import ActivityPreview, icon_for_activity


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.set_title("Journal")
        self.set_default_size(1180, 760)
        self.set_size_request(760, 520)

        self.store = ActivityStore()
        self.query = ""
        self.type_filter: ActivityType | None = None
        self.selected_activity: Activity | None = None

        self._build_ui()
        self._load()

    def _build_ui(self) -> None:
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar)

        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        header.set_title_widget(Adw.WindowTitle(title="Journal", subtitle="Activity history from Zeitgeist"))
        toolbar.add_top_bar(header)

        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Refresh")
        refresh.connect("clicked", lambda *_: self._refresh())
        header.pack_start(refresh)

        self.search = Gtk.SearchEntry(placeholder_text="Search activity")
        self.search.set_width_chars(28)
        self.search.connect("search-changed", self._on_search_changed)
        header.pack_end(self.search)

        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic", tooltip_text="Main Menu")
        menu_button.set_menu_model(self._menu_model())
        header.pack_end(menu_button)

        self.split = Adw.NavigationSplitView()
        self.split.set_min_sidebar_width(250)
        self.split.set_max_sidebar_width(340)
        toolbar.set_content(self.split)

        sidebar_page = Adw.NavigationPage(title="Filters")
        sidebar_page.set_child(self._sidebar())
        self.split.set_sidebar(sidebar_page)

        content_page = Adw.NavigationPage(title="Activities")
        content_page.set_child(self._content())
        self.split.set_content(content_page)

    def _sidebar(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_top(18)
        box.set_margin_bottom(18)
        box.set_margin_start(18)
        box.set_margin_end(18)

        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        hero.add_css_class("sidebar-hero")
        title = Gtk.Label(label="Activity Journal")
        title.add_css_class("title-2")
        title.set_halign(Gtk.Align.START)
        subtitle = Gtk.Label(label="Browse documents, websites, applications, and files you used recently.")
        subtitle.set_wrap(True)
        subtitle.add_css_class("dim-label")
        subtitle.set_halign(Gtk.Align.START)
        hero.append(title)
        hero.append(subtitle)
        box.append(hero)

        group = Adw.PreferencesGroup(title="Types")
        self.type_rows: dict[ActivityType | None, Adw.ActionRow] = {}
        for label, icon, activity_type in [
            ("All Activity", "view-list-symbolic", None),
            ("Files", "text-x-generic-symbolic", ActivityType.FILE),
            ("Web", "web-browser-symbolic", ActivityType.WEB),
            ("Applications", "application-x-executable-symbolic", ActivityType.APPLICATION),
            ("Email", "mail-message-new-symbolic", ActivityType.EMAIL),
        ]:
            row = Adw.ActionRow(title=label)
            row.add_prefix(Gtk.Image.new_from_icon_name(icon))
            row.set_activatable(True)
            row.connect("activated", self._on_type_selected, activity_type)
            group.add(row)
            self.type_rows[activity_type] = row
        box.append(group)

        status = Adw.PreferencesGroup(title="Source")
        self.source_row = Adw.ActionRow(title="Zeitgeist", subtitle="Connecting")
        self.source_row.add_prefix(Gtk.Image.new_from_icon_name("network-server-symbolic"))
        status.add(self.source_row)
        box.append(status)

        box.append(Gtk.Box(vexpand=True))
        return box

    def _content(self) -> Gtk.Widget:
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        paned.set_wide_handle(True)
        paned.set_position(560)

        self.list_box = Gtk.ListBox()
        self.list_box.add_css_class("boxed-list")
        self.list_box.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.list_box.connect("row-selected", self._on_row_selected)

        self.list_stack = Gtk.Stack()
        self.list_stack.set_vexpand(True)
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(self.list_box)
        scroll.set_margin_top(18)
        scroll.set_margin_bottom(18)
        scroll.set_margin_start(18)
        scroll.set_margin_end(12)
        self.list_stack.add_named(scroll, "list")
        self.list_stack.add_named(self._empty_state(), "empty")
        paned.set_start_child(self.list_stack)
        paned.set_resize_start_child(True)
        paned.set_shrink_start_child(False)

        detail_scroll = Gtk.ScrolledWindow()
        detail_scroll.set_margin_top(18)
        detail_scroll.set_margin_bottom(18)
        detail_scroll.set_margin_start(12)
        detail_scroll.set_margin_end(18)
        detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        detail_scroll.set_child(detail_box)

        self.preview = ActivityPreview()
        self.preview.set_activity(None)
        detail_box.append(self.preview)
        detail_box.append(self._actions())
        paned.set_end_child(detail_scroll)
        paned.set_resize_end_child(True)
        paned.set_shrink_end_child(False)

        return paned

    def _actions(self) -> Gtk.Widget:
        group = Adw.PreferencesGroup(title="Actions")
        self.open_row = Adw.ActionRow(title="Open", subtitle="Open with the default application")
        self.open_row.add_prefix(Gtk.Image.new_from_icon_name("document-open-symbolic"))
        self.open_row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
        self.open_row.set_activatable(True)
        self.open_row.connect("activated", lambda *_: self._open_selected())
        group.add(self.open_row)

        self.folder_row = Adw.ActionRow(title="Show in Files", subtitle="Open the containing folder")
        self.folder_row.add_prefix(Gtk.Image.new_from_icon_name("folder-open-symbolic"))
        self.folder_row.add_suffix(Gtk.Image.new_from_icon_name("go-next-symbolic"))
        self.folder_row.set_activatable(True)
        self.folder_row.connect("activated", lambda *_: self._open_selected_folder())
        group.add(self.folder_row)
        return group

    def _empty_state(self) -> Gtk.Widget:
        status = Adw.StatusPage()
        status.set_icon_name("system-search-symbolic")
        status.set_title("No Activities Found")
        status.set_description("Try a broader search or refresh Zeitgeist.")
        return status

    def _load(self) -> None:
        self.store.load()
        if self.store.using_fallback:
            self.source_row.set_title("Recent Files")
            self.source_row.set_subtitle("Zeitgeist unavailable; using local recent-file history")
            if self.store.last_error:
                self.toast_overlay.add_toast(Adw.Toast(title="Zeitgeist is unavailable; showing recent files instead"))
        else:
            self.source_row.set_title("Zeitgeist")
            self.source_row.set_subtitle(f"{len(self.store.activities)} events loaded")
        self._refresh_rows()

    def _refresh(self) -> None:
        self.store.refresh()
        self._load()

    def _refresh_rows(self) -> None:
        while row := self.list_box.get_first_child():
            self.list_box.remove(row)

        activities = self.store.filtered(self.query, self.type_filter)
        if not activities:
            self.list_stack.set_visible_child_name("empty")
            self.preview.set_activity(None)
            return

        self.list_stack.set_visible_child_name("list")
        first_row = None
        for group in self.store.grouped(activities):
            header = Gtk.ListBoxRow(selectable=False, activatable=False)
            label = Gtk.Label(label=group.title)
            label.add_css_class("timeline-date")
            label.set_halign(Gtk.Align.START)
            label.set_margin_top(12)
            label.set_margin_bottom(6)
            label.set_margin_start(12)
            header.set_child(label)
            self.list_box.append(header)

            for activity in group.activities:
                row = ActivityRow(activity)
                self.list_box.append(row)
                first_row = first_row or row

        if first_row is not None:
            self.list_box.select_row(first_row)

    def _on_search_changed(self, entry: Gtk.SearchEntry) -> None:
        self.query = entry.get_text()
        self._refresh_rows()

    def _on_type_selected(self, _row: Adw.ActionRow, activity_type: ActivityType | None) -> None:
        self.type_filter = activity_type
        for value, row in self.type_rows.items():
            row.set_subtitle("Selected" if value == activity_type else "")
        self._refresh_rows()

    def _on_row_selected(self, _list: Gtk.ListBox, row: Gtk.ListBoxRow | None) -> None:
        if not isinstance(row, ActivityRow):
            return
        self.selected_activity = row.activity
        self.preview.set_activity(row.activity)
        has_file = row.activity.activity_type == ActivityType.FILE and row.activity.path is not None
        self.folder_row.set_sensitive(has_file)

    def _open_selected(self) -> None:
        if not self.selected_activity:
            return
        launch_uri(self.selected_activity.uri, self)

    def _open_selected_folder(self) -> None:
        if not self.selected_activity or not self.selected_activity.path:
            return
        launch_uri(self.selected_activity.path.parent.as_uri(), self)

    def _menu_model(self) -> Gio.Menu:
        menu = Gio.Menu()
        menu.append("Quit", "app.quit")
        return menu


class ActivityRow(Gtk.ListBoxRow):
    def __init__(self, activity: Activity) -> None:
        super().__init__()
        self.activity = activity
        self.add_css_class("activity-row")
        row = Adw.ActionRow(title=activity.title, subtitle=activity.subtitle)
        row.add_prefix(Gtk.Image.new_from_icon_name(icon_for_activity(activity)))
        badge = Gtk.Label(label=activity.event_type.value.title())
        badge.add_css_class("pill")
        row.add_suffix(badge)
        self.set_child(row)


def launch_uri(uri: str, window: Gtk.Window) -> None:
    try:
        Gio.AppInfo.launch_default_for_uri(uri, None)
    except Exception:
        try:
            subprocess.Popen(["xdg-open", uri])
        except OSError:
            if isinstance(window, MainWindow):
                window.toast_overlay.add_toast(Adw.Toast(title="Could not open item"))
