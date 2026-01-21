"""Cache cleanup module."""

import shutil
from pathlib import Path
from typing import List

from .base import CleanupModule, CleanupItem
from ..core import get_directory_size, expand_user_path
from ..safety import validate_cleanup_path


class CachesModule(CleanupModule):
    """Clean up user and system caches."""

    CACHE_PATHS = [
        "~/Library/Caches",
        "/Library/Caches",
    ]

    @property
    def name(self) -> str:
        return "caches"

    @property
    def description(self) -> str:
        return "User and System Caches"

    @property
    def icon(self) -> str:
        return "\U0001f4c1"  # Folder icon

    def analyze(self, deep: bool = False) -> List[CleanupItem]:
        """Find cache directories and calculate sizes."""
        items = []

        for cache_base in self.CACHE_PATHS:
            cache_path = expand_user_path(cache_base)

            if not cache_path.exists() or not cache_path.is_dir():
                continue

            try:
                # Enumerate subdirectories in cache
                for entry in cache_path.iterdir():
                    if not entry.is_dir():
                        continue

                    # Skip certain system-critical caches
                    if self._should_skip(entry.name):
                        continue

                    is_safe, _ = validate_cleanup_path(entry)
                    if not is_safe:
                        continue

                    size = get_directory_size(entry)
                    if size > 0:
                        items.append(CleanupItem(
                            path=entry,
                            size=size,
                            description=f"{entry.name}",
                            item_type='directory',
                            metadata={'base': cache_base}
                        ))
            except PermissionError:
                continue

        # Sort by size descending
        items.sort(key=lambda x: x.size, reverse=True)
        return items

    def _should_skip(self, name: str) -> bool:
        """Check if a cache directory should be skipped."""
        # Skip critical system caches
        skip_patterns = [
            'com.apple.boot',
            'com.apple.kext',
            'com.apple.kernel',
            'com.apple.dyld',
        ]
        name_lower = name.lower()
        return any(pattern in name_lower for pattern in skip_patterns)

    def clean(self, items: List[CleanupItem], dry_run: bool = True, deep: bool = False, force: bool = False) -> tuple[int, int]:
        """Delete cache directories."""
        cleaned = 0
        freed = 0

        for item in items:
            if item.path is None:
                continue

            # Re-validate before deletion
            is_safe, reason = validate_cleanup_path(item.path)
            if not is_safe:
                print(f"   Skipping (safety): {item.path}")
                continue

            if dry_run:
                print(f"   [DRY RUN] Would delete: {item.path}")
                cleaned += 1
                freed += item.size
            else:
                try:
                    shutil.rmtree(item.path)
                    print(f"   Deleted: {item.path}")
                    cleaned += 1
                    freed += item.size
                except (OSError, PermissionError) as e:
                    print(f"   Failed to delete {item.path}: {e}")

        return cleaned, freed
