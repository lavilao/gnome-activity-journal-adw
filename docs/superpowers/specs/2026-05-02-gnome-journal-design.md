# GNOME Activity Journal - Design Specification

**Project:** `gnome-journal` — Modern GTK4/libadwaita Activity Journal
**Date:** 2026-05-02
**Status:** Approved for Implementation

## Overview

A semantic desktop activity browser that uses Zeitgeist via DBus to display and search user activities (files, websites, emails, contacts) in a chronological timeline with filtering and tagging capabilities. Follows GNOME HIG for libadwaita.

## Architecture

```
┌─────────────────────────────────────────────┐
│              UI Layer (GTK4/libadwaita)     │
│  - MainWindow with AdwNavigationSplitView   │
│  - TimelineView (grouped by date)           │
│  - SearchView with filters                  │
│  - ActivityDetail sheet                    │
│  - TagManager popover                       │
└─────────────────────────────────────────────┘
                      │
┌─────────────────────────────────────────────┐
│           Business Logic Layer               │
│  - ActivityStore (models)                   │
│  - SearchService                           │
│  - FilterService                           │
│  - TagService                              │
└─────────────────────────────────────────────┘
                      │
┌─────────────────────────────────────────────┐
│           Data Access Layer                  │
│  - ZeitgeistClient (DBus)                   │
│  - EventCache (local SQLite)               │
│  - TagStorage                              │
└─────────────────────────────────────────────┘
```

## Key Components

| Component | Responsibility |
|-----------|----------------|
| `main.py` | App entry point, window setup |
| `zeitgeist_client.py` | DBus connection to Zeitgeist, queries |
| `models.py` | Activity, Event, Tag data classes |
| `activity_store.py` | Activity data management |
| `tag_service.py` | Tag CRUD operations |
| `views/main_window.py` | Main AdwNavigationSplitView |
| `views/timeline.py` | Chronological activity list |
| `views/search.py` | Search with filters |
| `views/detail.py` | Activity detail sheet |
| `views/tag_manager.py` | Tag editing popover |

## Features (MVP)

- ✅ Timeline view grouped by day
- ✅ Connect to Zeitgeist via DBus
- ✅ Display file activities (open, create, modify)
- ✅ Display web browser activities
- ✅ Basic search (text search on activity content)
- ✅ Filter by date range
- ✅ Filter by activity type (file, web, email)
- ✅ Open activity (launch associated app)
- ✅ Tag activities (add/remove tags, create new tags)

## UI Layout (Following HIG)

```
┌──────────────────┬────────────────────────────────┐
│ AdwNavigationSplitView                      │
│ ┌────────────┬─┴──────────────────────────┐ │
│ │ Sidebar    │ Content                     │ │
│ │           │                              │ │
│ │ [Today]   │ [Search Bar] [Filter]       │ │
│ │ [Yesterday] │                          │ │
│ │ [Week]    │ Timeline (grouped)          │ │
│ │ [Month]   │                            │ │
│ │ [Older]   │ ───────────────────────     │ │
│ │           │ ActivityItem → [tag icon]    │ │
│ │ ───────── │ ActivityItem                │ │
│ │ Tags     │                            │ │
│ │ #work   │                             │ │
│ │ #docs   │                             │ │
│ │ #misc   │                             │ │
│ └─────────┴─────────────────────────────┘ │
│ Status Bar: "X activities"                  │
└─────────────────────────────────────────────┘
```

### Activity List Item HIG Specs
- 48px minimum height
- Icon (32x32) + Title + Subtitle (timestamp)
- Tags displayed as chips below
- Hover: Show action buttons (open, tag, bookmark)

## Dependencies

- `pygobject` (GTK4 bindings)
- `libadwaita` (GTK4 - Python bindings)
- `dbus-python` (DBus bindings)
- `python-dateutil` (date parsing)
- Python 3.14+

## Error Handling

- Zeitgeist not running → Show banner "Zeitgeist not available"
- DBus connection failure → Retry with exponential backoff, show error after 3 failures
- Empty results → Show "No activities found" placeholder