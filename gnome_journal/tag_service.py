"""Tag management service."""

import logging
import json
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, field

from gnome_journal.models import Tag

logger = logging.getLogger(__name__)

TAG_DB_PATH = Path.home() / ".local" / "share" / "gnome-journal" / "tags.json"


@dataclass
class TagService:
    """Service for managing tags."""

    _tags: dict[str, Tag] = field(default_factory=dict)
    _activity_tags: dict[str, List[str]] = field(default_factory=dict)
    _loaded: bool = field(default=False, repr=False)

    @property
    def tags(self) -> List[Tag]:
        """Get all tags."""
        return list(self._tags.values())

    def load(self) -> bool:
        """Load tags from disk."""
        if not TAG_DB_PATH.exists():
            self._loaded = True
            return True

        try:
            TAG_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            with open(TAG_DB_PATH, "r") as f:
                data = json.load(f)
                self._tags = {t["name"]: Tag(**t) for t in data.get("tags", [])}
                self._activity_tags = data.get("activity_tags", {})
            self._loaded = True
            logger.info(f"Loaded {len(self._tags)} tags")
            return True
        except Exception as e:
            logger.error(f"Failed to load tags: {e}")
            return False

    def save(self) -> bool:
        """Save tags to disk."""
        try:
            TAG_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "tags": [vars(t) for t in self._tags.values()],
                "activity_tags": self._activity_tags,
            }
            with open(TAG_DB_PATH, "w") as f:
                json.dump(data, f, indent=2)
            logger.info("Tags saved")
            return True
        except Exception as e:
            logger.error(f"Failed to save tags: {e}")
            return False

    def create_tag(self, name: str, color: str = "#6E6E6E") -> Tag:
        """Create a new tag."""
        tag = Tag(name=name, color=color)
        self._tags[name] = tag
        self.save()
        return tag

    def delete_tag(self, name: str) -> bool:
        """Delete a tag."""
        if name in self._tags:
            del self._tags[name]
            for act_id in self._activity_tags:
                if name in self._activity_tags[act_id]:
                    self._activity_tags[act_id].remove(name)
            self.save()
            return True
        return False

    def add_tag_to_activity(self, activity_id: str, tag_name: str) -> bool:
        """Add tag to activity."""
        if tag_name not in self._tags:
            logger.warning(f"Tag {tag_name} does not exist")
            return False

        if activity_id not in self._activity_tags:
            self._activity_tags[activity_id] = []

        if tag_name not in self._activity_tags[activity_id]:
            self._activity_tags[activity_id].append(tag_name)
            self.save()
        return True

    def remove_tag_from_activity(self, activity_id: str, tag_name: str) -> bool:
        """Remove tag from activity."""
        if activity_id in self._activity_tags:
            if tag_name in self._activity_tags[activity_id]:
                self._activity_tags[activity_id].remove(tag_name)
                self.save()
                return True
        return False

    def get_tags_for_activity(self, activity_id: str) -> List[Tag]:
        """Get all tags for an activity."""
        tag_names = self._activity_tags.get(activity_id, [])
        return [self._tags[name] for name in tag_names if name in self._tags]

    def get_activities_with_tag(self, tag_name: str) -> List[str]:
        """Get activity IDs with a specific tag."""
        return [
            act_id for act_id, tags in self._activity_tags.items()
            if tag_name in tags
        ]