"""Abstract base class for cleanup modules."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class CleanupItem:
    """Represents an item that can be cleaned up."""
    path: Optional[Path]  # None for special items like snapshots
    size: int
    description: str
    item_type: str  # 'file', 'directory', 'snapshot'
    metadata: Optional[dict] = None  # Extra data (e.g., snapshot name)


class CleanupModule(ABC):
    """Abstract base class for all cleanup modules."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Module identifier (e.g., 'caches')."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of what this module cleans."""
        pass

    @property
    @abstractmethod
    def icon(self) -> str:
        """Icon/emoji for display."""
        pass

    @abstractmethod
    def analyze(self, deep: bool = False) -> List[CleanupItem]:
        """
        Scan and find items that can be cleaned.

        Args:
            deep: If True, include deep cleanup targets (re-downloadable deps, build artifacts)

        Returns:
            List of CleanupItem objects representing cleanable items.
        """
        pass

    @abstractmethod
    def clean(self, items: List[CleanupItem], dry_run: bool = True, deep: bool = False, force: bool = False) -> tuple[int, int]:
        """
        Perform cleanup of the specified items.

        Args:
            items: List of CleanupItem objects to clean
            dry_run: If True, simulate cleanup without actually deleting
            deep: If True, deep cleanup mode is enabled
            force: If True, skip confirmation prompts for guarded actions

        Returns:
            Tuple of (items_cleaned, bytes_freed)
        """
        pass

    def get_total_size(self, items: List[CleanupItem]) -> int:
        """Calculate total size of all items."""
        return sum(item.size for item in items)

    def get_item_count(self, items: List[CleanupItem]) -> int:
        """Get count of items."""
        return len(items)
