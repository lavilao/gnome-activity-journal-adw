"""Tag service placeholder.

The current journal replacement focuses on Zeitgeist activity browsing and file
preview. This lightweight service keeps the old module importable for future tag
UI work without coupling tags to the activity model yet.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TagService:
    tags: dict[str, set[str]] = field(default_factory=dict)

    def load(self) -> None:
        return None

    def tags_for_activity(self, activity_id: str) -> list[str]:
        return sorted(name for name, activity_ids in self.tags.items() if activity_id in activity_ids)
