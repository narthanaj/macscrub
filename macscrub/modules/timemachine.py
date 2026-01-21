"""Time Machine local snapshot cleanup module."""

import re
import subprocess
from typing import List

from .base import CleanupModule, CleanupItem
from ..core import run_command


class TimeMachineModule(CleanupModule):
    """Clean up local Time Machine APFS snapshots."""

    @property
    def name(self) -> str:
        return "timemachine"

    @property
    def description(self) -> str:
        return "Local APFS Time Machine Snapshots"

    @property
    def icon(self) -> str:
        return "\U0001f4e6"  # Package icon

    def analyze(self, deep: bool = False) -> List[CleanupItem]:
        """Find local Time Machine snapshots."""
        items = []

        # Get list of local snapshots
        output = run_command(['tmutil', 'listlocalsnapshots', '/'])
        if not output:
            return items

        # Parse snapshot names
        snapshots = []
        for line in output.split('\n'):
            line = line.strip()
            if line.startswith('com.apple.TimeMachine'):
                snapshots.append(line)

        if not snapshots:
            return items

        # Get snapshot sizes using tmutil
        for snapshot in snapshots:
            # Estimate size - tmutil doesn't directly provide sizes
            # We'll mark size as 0 and note it's estimated in aggregate
            items.append(CleanupItem(
                path=None,
                size=0,  # Size calculated differently for snapshots
                description=f"Snapshot: {snapshot}",
                item_type='snapshot',
                metadata={'snapshot_name': snapshot}
            ))

        # Try to get total snapshot size from disk utility
        if items:
            total_size = self._estimate_snapshot_size()
            if total_size > 0 and len(items) > 0:
                # Distribute size evenly for display purposes
                per_snapshot = total_size // len(items)
                for item in items:
                    item.size = per_snapshot

        return items

    def _estimate_snapshot_size(self) -> int:
        """Estimate total local snapshot size."""
        # Use diskutil to get purgeable space which includes snapshots
        output = run_command(['diskutil', 'apfs', 'list'])
        if not output:
            return 0

        # Look for "Purgeable" in output
        # This is a rough estimate
        try:
            # Try to find snapshot-related size info
            for line in output.split('\n'):
                if 'Snapshot' in line and 'GB' in line:
                    # Extract size
                    match = re.search(r'(\d+\.?\d*)\s*GB', line)
                    if match:
                        return int(float(match.group(1)) * 1024 * 1024 * 1024)
        except (ValueError, AttributeError):
            pass

        # Default estimate based on typical snapshot sizes
        return 0

    def clean(self, items: List[CleanupItem], dry_run: bool = True, deep: bool = False, force: bool = False) -> tuple[int, int]:
        """Delete local Time Machine snapshots."""
        cleaned = 0
        freed = 0

        for item in items:
            if item.item_type != 'snapshot' or not item.metadata:
                continue

            snapshot_name = item.metadata.get('snapshot_name')
            if not snapshot_name:
                continue

            if dry_run:
                print(f"   [DRY RUN] Would delete snapshot: {snapshot_name}")
                cleaned += 1
                freed += item.size
            else:
                # Extract date from snapshot name for deletion
                # Format: com.apple.TimeMachine.2024-01-15-120000.local
                date_match = re.search(r'(\d{4}-\d{2}-\d{2})-\d{6}', snapshot_name)
                if date_match:
                    date_str = date_match.group(1)
                    result = subprocess.run(
                        ['tmutil', 'deletelocalsnapshots', date_str],
                        capture_output=True,
                        text=True
                    )
                    if result.returncode == 0:
                        print(f"   Deleted snapshot: {snapshot_name}")
                        cleaned += 1
                        freed += item.size
                    else:
                        print(f"   Failed to delete: {snapshot_name}")

        return cleaned, freed
