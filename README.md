# GNOME Activity Journal

A modern GTK4 Activity Journal with Zeitgeist integration.

## System Dependencies

This application requires the following system packages:

- `libgtk-4-1` - GTK4 library
- `libadwaita-1-0` - GNOME's Adwaita widgets
- `gir1.2-adw-1` - GObject introspection for Adwaita
- `python3-dbus` - Python DBus bindings (system package)
- `gir1.2-gtk-4-0` - GTK4 GObject introspection

## Installation

On Debian/Ubuntu:
```bash
sudo apt install libgtk-4-1 libadwaita-1-0 gir1.2-adw-1 python3-dbus gir1.2-gtk-4-0
```

## Development

```bash
uv sync
```

## Running

```bash
python main.py
# or
gnome-journal
```