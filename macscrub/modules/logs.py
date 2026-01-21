"""Log cleanup module."""

import shutil
from pathlib import Path
from typing import List

from .base import CleanupModule, CleanupItem
from ..core import get_directory_size, get_file_size, expand_user_path
from ..safety import validate_cleanup_path


class LogsModule(CleanupModule):
    """Clean up system and user logs."""

    LOG_PATHS = [
        "~/Library/Logs",
        "/Library/Logs",
        "/var/log",
        "/private/var/log",
    ]

    # Only clean archived/rotated logs, not active ones
    CLEANABLE_EXTENSIONS = ['.gz', '.bz2', '.old', '.1', '.2', '.3', '.4', '.5']

    @property
    def name(self) -> str:
        return "logs"

    @property
    def description(self) -> str:
        return "Archived and Rotated Logs"

    @property
    def icon(self) -> str:
        return "\U0001f4dc"  # Scroll icon

    def analyze(self, deep: bool = False) -> List[CleanupItem]:
        """Find log files that can be safely cleaned."""
        items = []

        for log_base in self.LOG_PATHS:
            log_path = expand_user_path(log_base)

            if not log_path.exists():
                continue

            try:
                # Find archived log files
                for entry in log_path.rglob('*'):
                    if entry.is_file():
                        if self._is_cleanable_log(entry):
                            is_safe, _ = validate_cleanup_path(entry)
                            if is_safe:
                                size = get_file_size(entry)
                                if size > 0:
                                    items.append(CleanupItem(
                                        path=entry,
                                        size=size,
                                        description=f"{entry.name}",
                                        item_type='file',
                                        metadata={'base': log_base}
                                    ))
                    elif entry.is_dir():
                        # Check for old log directories (e.g., DiagnosticReports)
                        if self._is_cleanable_log_dir(entry):
                            is_safe, _ = validate_cleanup_path(entry)
                            if is_safe:
                                size = get_directory_size(entry)
                                if size > 0:
                                    items.append(CleanupItem(
                                        path=entry,
                                        size=size,
                                        description=f"{entry.name}/",
                                        item_type='directory',
                                        metadata={'base': log_base}
                                    ))
            except PermissionError:
                continue

        # Sort by size descending
        items.sort(key=lambda x: x.size, reverse=True)
        return items

    def _is_cleanable_log(self, path: Path) -> bool:
        """Check if a log file is safe to clean."""
        name = path.name.lower()

        # Clean archived/rotated logs
        for ext in self.CLEANABLE_EXTENSIONS:
            if name.endswith(ext):
                return True

        # Clean old diagnostic reports
        if 'diagnosticreport' in str(path).lower():
            return True

        return False

    def _is_cleanable_log_dir(self, path: Path) -> bool:
        """Check if a log directory is safe to clean."""
        name = path.name.lower()
        cleanable_dirs = ['diagnosticreports', 'crashreporter', 'archived']
        return any(d in name for d in cleanable_dirs)

    def clean(self, items: List[CleanupItem], dry_run: bool = True, deep: bool = False, force: bool = False) -> tuple[int, int]:
        """Delete log files and directories."""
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
                    if item.item_type == 'directory':
                        shutil.rmtree(item.path)
                    else:
                        item.path.unlink()
                    print(f"   Deleted: {item.path}")
                    cleaned += 1
                    freed += item.size
                except (OSError, PermissionError) as e:
                    print(f"   Failed to delete {item.path}: {e}")

        return cleaned, freed
