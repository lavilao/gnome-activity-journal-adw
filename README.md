# GNOME Journal

A modern GTK4/libadwaita replacement for GNOME Activity Journal, written in Python.

It reads activity history from Zeitgeist over DBus and presents it with an Adwaita-native split view, search, type filters, timeline grouping, and a detail pane with file previews.

## Features

- GTK4/libadwaita UI following GNOME HIG patterns.
- Header bar with native window controls for minimize, maximize, and close, using `Gtk.HeaderBar`.
- Zeitgeist integration through `org.gnome.zeitgeist.Engine`.
- Recent-files fallback when Zeitgeist is unavailable.
- File previews for images, text/code, folders, audio/video, and generic file metadata.
- URI actions to open the selected item or reveal a file in Files.

## Dependencies

Install the system libraries used by PyGObject:

```bash
sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 python3-dbus zeitgeist
```

Package names vary by distribution. The app can still run without Zeitgeist, but it will only show local recent-file history.

## Run

```bash
python3 main.py
```

Or, with the project installed:

```bash
gnome-journal
```
