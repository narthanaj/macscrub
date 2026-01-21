"""Trash cleanup module."""

import shutil
from pathlib import Path
from typing import List
import pwd
import os

from .base import CleanupModule, CleanupItem
from ..core import get_directory_size, expand_user_path
from ..safety import validate_cleanup_path


class TrashModule(CleanupModule):
    """Empty the system trash."""

    @property
    def name(self) -> str:
        return "trash"

    @property
    def description(self) -> str:
        return "System Trash"

    @property
    def icon(self) -> str:
        return "\U0001f5d1\ufe0f"  # Wastebasket icon

    def analyze(self, deep: bool = False) -> List[CleanupItem]:
        """Find trash contents."""
        items = []

        # Get all user trash directories
        trash_paths = self._get_all_trash_paths()

        for trash_path in trash_paths:
            if not trash_path.exists() or not trash_path.is_dir():
                continue

            try:
                total_size = 0
                item_count = 0

                for entry in trash_path.iterdir():
                    if entry.is_file():
                        try:
                            total_size += entry.stat().st_size
                            item_count += 1
                        except (OSError, PermissionError):
                            pass
                    elif entry.is_dir():
                        total_size += get_directory_size(entry)
                        item_count += 1

                if total_size > 0:
                    items.append(CleanupItem(
                        path=trash_path,
                        size=total_size,
                        description=f"Trash ({item_count} items)",
                        item_type='directory',
                        metadata={'item_count': item_count, 'trash_path': str(trash_path)}
                    ))

            except PermissionError:
                continue

        return items

    def _get_all_trash_paths(self) -> List[Path]:
        """Get trash paths for all users (when running as root)."""
        paths = []

        # Current user's trash
        paths.append(expand_user_path("~/.Trash"))

        # If running as root, also check other users' trash
        if os.geteuid() == 0:
            try:
                users_dir = Path("/Users")
                if users_dir.exists():
                    for user_dir in users_dir.iterdir():
                        if user_dir.is_dir() and user_dir.name not in ['Shared', '.localized']:
                            trash = user_dir / ".Trash"
                            if trash.exists() and trash not in paths:
                                paths.append(trash)
            except PermissionError:
                pass

        return paths

    def clean(self, items: List[CleanupItem], dry_run: bool = True, deep: bool = False, force: bool = False) -> tuple[int, int]:
        """Empty trash directories."""
        cleaned = 0
        freed = 0

        for item in items:
            if item.path is None:
                continue

            # Validate it's actually a trash directory
            if '.Trash' not in str(item.path):
                print(f"   Skipping (not trash): {item.path}")
                continue

            is_safe, _ = validate_cleanup_path(item.path)
            if not is_safe:
                print(f"   Skipping (safety): {item.path}")
                continue

            if dry_run:
                print(f"   [DRY RUN] Would empty: {item.path}")
                cleaned += 1
                freed += item.size
            else:
                try:
                    # Delete contents but keep the .Trash directory itself
                    for entry in item.path.iterdir():
                        if entry.is_file():
                            entry.unlink()
                        else:
                            shutil.rmtree(entry)
                    print(f"   Emptied: {item.path}")
                    cleaned += 1
                    freed += item.size
                except (OSError, PermissionError) as e:
                    print(f"   Failed to empty {item.path}: {e}")

        return cleaned, freed
