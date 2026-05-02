#!/usr/bin/env python3
"""Compatibility entry point for running from a source checkout."""

from gnome_journal.app import main


if __name__ == "__main__":
    raise SystemExit(main())
