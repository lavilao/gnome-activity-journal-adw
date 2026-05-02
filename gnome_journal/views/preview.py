"""Preview widgets for activity subjects."""

from __future__ import annotations

import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlparse

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, GdkPixbuf, Gio, Gtk

from gnome_journal.models import Activity, ActivityType

TEXT_MIME_PREFIXES = ("text/", "application/json", "application/xml", "application/x-yaml")
IMAGE_MIME_PREFIXES = ("image/",)
MEDIA_MIME_PREFIXES = ("audio/", "video/")


class ActivityPreview(Gtk.Box):
    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.add_css_class("preview-card")
        self.set_vexpand(True)
        self._activity: Activity | None = None

    def set_activity(self, activity: Activity | None) -> None:
        self._activity = activity
        self._clear()
        if activity is None:
            self._empty()
            return
        if activity.activity_type == ActivityType.FILE:
            self._file_preview(activity)
        elif activity.activity_type == ActivityType.WEB:
            self._uri_preview(activity, "web-browser-symbolic", "Web Page")
        elif activity.activity_type == ActivityType.EMAIL:
            self._uri_preview(activity, "mail-message-new-symbolic", "Email")
        else:
            self._uri_preview(activity, icon_for_activity(activity), activity.activity_type.value.title())

    def _file_preview(self, activity: Activity) -> None:
        path = activity.path
        if path is None or not path.exists():
            self._missing_file(activity)
            return

        mime = activity.mime_type or mimetypes.guess_type(path.name)[0] or ""
        if path.is_dir():
            self._folder_preview(path)
        elif mime.startswith(IMAGE_MIME_PREFIXES):
            self._image_preview(path)
        elif mime.startswith(TEXT_MIME_PREFIXES) or path.suffix.lower() in {".md", ".py", ".txt", ".log", ".csv"}:
            self._text_preview(path)
        elif mime.startswith(MEDIA_MIME_PREFIXES):
            self._media_preview(path)
        else:
            self._generic_file_preview(path, mime)

    def _image_preview(self, path: Path) -> None:
        picture = Gtk.Picture.new_for_file(Gio.File.new_for_path(str(path)))
        picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        picture.set_vexpand(True)
        picture.set_size_request(280, 260)
        picture.add_css_class("image-preview")
        self.append(picture)
        self._metadata(path)

    def _text_preview(self, path: Path) -> None:
        title = Gtk.Label(label="Text Preview")
        title.add_css_class("heading")
        title.set_halign(Gtk.Align.START)
        self.append(title)

        view = Gtk.TextView()
        view.set_editable(False)
        view.set_cursor_visible(False)
        view.set_monospace(True)
        view.add_css_class("text-preview")
        buffer = view.get_buffer()
        try:
            buffer.set_text(path.read_text(errors="replace")[:16_000])
        except OSError as exc:
            buffer.set_text(f"Could not read file: {exc}")

        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(view)
        scrolled.set_vexpand(True)
        scrolled.set_min_content_height(240)
        self.append(scrolled)
        self._metadata(path)

    def _folder_preview(self, path: Path) -> None:
        self._large_icon("folder-symbolic", path.name, str(path))
        grid = Gtk.FlowBox()
        grid.set_selection_mode(Gtk.SelectionMode.NONE)
        grid.set_max_children_per_line(4)
        grid.set_min_children_per_line(2)
        grid.add_css_class("folder-grid")
        try:
            children = sorted(path.iterdir(), key=lambda item: (not item.is_dir(), item.name.casefold()))[:12]
        except OSError:
            children = []
        for child in children:
            item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            item.set_size_request(92, 82)
            item.append(Gtk.Image.new_from_icon_name("folder-symbolic" if child.is_dir() else "text-x-generic-symbolic"))
            label = Gtk.Label(label=child.name)
            label.set_ellipsize(3)
            item.append(label)
            grid.append(item)
        self.append(grid)
        self._metadata(path)

    def _media_preview(self, path: Path) -> None:
        video = Gtk.Video.new_for_file(Gio.File.new_for_path(str(path)))
        video.set_vexpand(True)
        video.set_size_request(280, 240)
        self.append(video)
        self._metadata(path)

    def _generic_file_preview(self, path: Path, mime: str) -> None:
        icon = icon_for_mime(mime)
        self._large_icon(icon, path.name, mime or "File")
        self._metadata(path)

    def _uri_preview(self, activity: Activity, icon_name: str, kind: str) -> None:
        self._large_icon(icon_name, activity.title, kind)
        uri = Gtk.Label(label=activity.uri)
        uri.set_wrap(True)
        uri.set_selectable(True)
        uri.add_css_class("dim-label")
        self.append(uri)

    def _missing_file(self, activity: Activity) -> None:
        self._large_icon("dialog-warning-symbolic", activity.title, "File no longer exists")
        path = activity.path
        if path:
            label = Gtk.Label(label=str(path))
            label.set_wrap(True)
            label.add_css_class("dim-label")
            self.append(label)

    def _metadata(self, path: Path) -> None:
        try:
            stat = path.stat()
        except OSError:
            return
        group = Adw.PreferencesGroup(title="Details")
        group.add(Adw.ActionRow(title="Location", subtitle=str(path.parent)))
        if not path.is_dir():
            group.add(Adw.ActionRow(title="Size", subtitle=format_size(stat.st_size)))
        group.add(Adw.ActionRow(title="Modified", subtitle=format_mtime(stat.st_mtime)))
        self.append(group)

    def _large_icon(self, icon_name: str, title: str, subtitle: str) -> None:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_halign(Gtk.Align.CENTER)
        image = Gtk.Image.new_from_icon_name(icon_name)
        image.set_pixel_size(96)
        image.add_css_class("preview-icon")
        label = Gtk.Label(label=title)
        label.add_css_class("title-2")
        label.set_wrap(True)
        label.set_justify(Gtk.Justification.CENTER)
        sub = Gtk.Label(label=subtitle)
        sub.add_css_class("dim-label")
        sub.set_wrap(True)
        sub.set_justify(Gtk.Justification.CENTER)
        box.append(image)
        box.append(label)
        box.append(sub)
        self.append(box)

    def _empty(self) -> None:
        self._large_icon("org.gnome.Nautilus-symbolic", "Select an Activity", "Preview files, folders, pages, and applications")

    def _clear(self) -> None:
        while child := self.get_first_child():
            self.remove(child)


def icon_for_activity(activity: Activity) -> str:
    if activity.activity_type == ActivityType.FILE:
        return icon_for_mime(activity.mime_type)
    return {
        ActivityType.WEB: "web-browser-symbolic",
        ActivityType.EMAIL: "mail-message-new-symbolic",
        ActivityType.APPLICATION: "application-x-executable-symbolic",
        ActivityType.CONTACT: "avatar-default-symbolic",
    }.get(activity.activity_type, "view-list-symbolic")


def icon_for_mime(mime: str) -> str:
    if mime.startswith("image/"):
        return "image-x-generic-symbolic"
    if mime.startswith("video/"):
        return "video-x-generic-symbolic"
    if mime.startswith("audio/"):
        return "audio-x-generic-symbolic"
    if mime == "application/pdf":
        return "x-office-document-symbolic"
    if mime.startswith("text/"):
        return "text-x-generic-symbolic"
    return "text-x-generic-symbolic"


def file_uri_to_path(uri: str) -> Path:
    return Path(unquote(urlparse(uri).path))


def format_size(size: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def format_mtime(timestamp: float) -> str:
    from datetime import datetime

    return datetime.fromtimestamp(timestamp).strftime("%b %-d, %Y, %-I:%M %p")
