# GNOME Journal Design

GNOME Journal is a Python GTK4/libadwaita activity browser backed by Zeitgeist.

## UI

- Use `Adw.ApplicationWindow` with `Adw.ToolbarView`.
- Use `Gtk.HeaderBar` and native title buttons for window controls.
- Use `Adw.NavigationSplitView` for filters and main content.
- Use a timeline list for activities and a persistent detail/preview pane.

## Data

- Query Zeitgeist over DBus through `org.gnome.zeitgeist.Engine`.
- Fall back to `~/.local/share/recently-used.xbel` when Zeitgeist is unavailable.
- Normalize records into `Activity` models before filtering or grouping.

## Preview

- Render image files with `Gtk.Picture`.
- Render text/code files with read-only `Gtk.TextView`.
- Render audio/video files with `Gtk.Video`.
- Render folders as a small file grid.
- Show metadata and launch actions for all file types.
