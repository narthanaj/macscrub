"""DevOps tools cleanup module (Xcode, Docker, Homebrew, Node, Pip)."""

import shutil
from pathlib import Path
from typing import List, Dict, Any

from .base import CleanupModule, CleanupItem
from ..core import (
    get_directory_size, expand_user_path, run_command, run_command_with_status,
    check_tool_available, confirm_guarded_action
)
from ..safety import validate_cleanup_path


class DevOpsModule(CleanupModule):
    """Clean up development tools caches and artifacts."""

    # Standard Xcode paths (always cleaned)
    STANDARD_XCODE_PATHS = [
        ("~/Library/Developer/Xcode/DerivedData", "Xcode DerivedData"),
    ]

    # Deep Xcode paths (only in deep mode)
    DEEP_XCODE_PATHS = [
        ("~/Library/Developer/Xcode/iOS DeviceSupport", "iOS Device Support"),
        ("~/Library/Developer/Xcode/watchOS DeviceSupport", "watchOS Device Support"),
        ("~/Library/Developer/Xcode/tvOS DeviceSupport", "tvOS Device Support"),
        ("~/Library/Developer/Xcode/Archives", "Xcode Archives"),
        ("~/Library/Developer/CoreSimulator/Caches", "Simulator Caches"),
    ]

    # Standard dev tool paths (always cleaned)
    STANDARD_OTHER_PATHS = [
        ("~/.npm/_cacache", "npm Cache"),
        ("~/.cache/pip", "pip Cache"),
        ("~/Library/Caches/pip", "pip Cache (Library)"),
        ("~/.docker/data", "Docker Data"),
        ("~/Library/Containers/com.docker.docker/Data/vms", "Docker VMs"),
    ]

    # Deep dev tool paths (only in deep mode - re-downloadable)
    DEEP_OTHER_PATHS = [
        ("~/.npm", "npm Directory (entire)"),
        ("~/.gradle/caches", "Gradle Cache"),
        ("~/.m2/repository", "Maven Repository"),
        ("~/.cargo/registry", "Cargo Registry"),
        ("~/go/pkg/mod", "Go Module Cache"),
        ("~/Library/Caches/Yarn", "Yarn Cache"),
        ("~/Library/Caches/pypoetry", "Poetry Cache"),
        ("~/.android/cache", "Android Cache"),
        ("~/Library/Android/sdk/system-images", "Android System Images"),
    ]

    # Deep commands - run specific CLI tools for aggressive cleanup
    DEEP_COMMANDS: List[Dict[str, Any]] = [
        {
            'name': 'docker_prune',
            'command': ['docker', 'system', 'prune', '-a', '--volumes', '--force'],
            'guard_message': 'This will delete ALL stopped containers, unused images, and volumes.',
            'requires_tool': 'docker',
            'description': 'Docker System Prune (all)',
        },
        {
            'name': 'go_modcache',
            'command': ['go', 'clean', '-modcache'],
            'requires_tool': 'go',
            'description': 'Go Module Cache',
        },
        {
            'name': 'pip_cache_purge',
            'command': ['pip3', 'cache', 'purge'],
            'requires_tool': 'pip3',
            'description': 'Pip Cache Purge',
        },
    ]

    @property
    def name(self) -> str:
        return "devops"

    @property
    def description(self) -> str:
        return "Development Tools (Xcode, Docker, npm, pip, etc.)"

    @property
    def icon(self) -> str:
        return "\U0001f6e0\ufe0f"  # Wrench icon

    def analyze(self, deep: bool = False) -> List[CleanupItem]:
        """Find development tool artifacts that can be cleaned."""
        items = []

        # Check standard Xcode paths
        for path_str, desc in self.STANDARD_XCODE_PATHS:
            path = expand_user_path(path_str)
            if path.exists() and path.is_dir():
                items.extend(self._analyze_directory(path, desc, deep=deep))

        # Check deep Xcode paths only in deep mode
        if deep:
            for path_str, desc in self.DEEP_XCODE_PATHS:
                path = expand_user_path(path_str)
                if path.exists() and path.is_dir():
                    items.extend(self._analyze_directory(path, desc, deep=deep))

        # Check standard dev tool paths
        for path_str, desc in self.STANDARD_OTHER_PATHS:
            path = expand_user_path(path_str)
            if path.exists() and path.is_dir():
                size = get_directory_size(path)
                if size > 0:
                    items.append(CleanupItem(
                        path=path,
                        size=size,
                        description=desc,
                        item_type='directory',
                        metadata={'category': desc, 'action_type': 'delete_directory'}
                    ))

        # Check deep dev tool paths only in deep mode
        if deep:
            for path_str, desc in self.DEEP_OTHER_PATHS:
                path = expand_user_path(path_str)
                if path.exists() and path.is_dir():
                    size = get_directory_size(path)
                    if size > 0:
                        items.append(CleanupItem(
                            path=path,
                            size=size,
                            description=f"[DEEP] {desc}",
                            item_type='directory',
                            metadata={'category': desc, 'action_type': 'delete_directory', 'deep_only': True}
                        ))

        # Check Homebrew
        items.extend(self._analyze_homebrew(deep=deep))

        # Add deep command items in deep mode
        if deep:
            items.extend(self._analyze_deep_commands())

        # Sort by size descending
        items.sort(key=lambda x: x.size, reverse=True)
        return items

    def _analyze_directory(self, base_path: Path, category: str, deep: bool = False) -> List[CleanupItem]:
        """Analyze a directory and return cleanable items."""
        items = []

        try:
            for entry in base_path.iterdir():
                if entry.is_dir():
                    is_safe, _ = validate_cleanup_path(entry, deep=deep)
                    if is_safe:
                        size = get_directory_size(entry)
                        if size > 0:
                            items.append(CleanupItem(
                                path=entry,
                                size=size,
                                description=f"{category}: {entry.name}",
                                item_type='directory',
                                metadata={'category': category, 'action_type': 'delete_directory'}
                            ))
        except PermissionError:
            pass

        return items

    def _analyze_homebrew(self, deep: bool = False) -> List[CleanupItem]:
        """Analyze Homebrew for cleanable items."""
        items = []

        # Check if brew is installed
        if not check_tool_available('brew'):
            return items

        # Get Homebrew cache info
        cache_output = run_command(['brew', '--cache'])
        if cache_output:
            cache_path = Path(cache_output)
            if cache_path.exists():
                size = get_directory_size(cache_path)
                if size > 0:
                    # In deep mode, use -s for scrub all; otherwise standard cleanup
                    metadata = {
                        'category': 'Homebrew',
                        'action_type': 'run_command',
                        'command': ['brew', 'cleanup', '-s'] if deep else ['brew', 'cleanup'],
                    }
                    items.append(CleanupItem(
                        path=cache_path,
                        size=size,
                        description=f"Homebrew Cache{' [DEEP scrub]' if deep else ''}",
                        item_type='directory',
                        metadata=metadata
                    ))

        return items

    def _analyze_deep_commands(self) -> List[CleanupItem]:
        """Find command-based cleanup targets for deep mode."""
        items = []

        for cmd_info in self.DEEP_COMMANDS:
            tool = cmd_info['requires_tool']
            if not check_tool_available(tool):
                continue

            # Estimate size based on tool
            estimated_size = self._estimate_command_size(cmd_info['name'])

            action_type = 'run_command_with_guard' if 'guard_message' in cmd_info else 'run_command'

            items.append(CleanupItem(
                path=None,
                size=estimated_size,
                description=f"[DEEP] {cmd_info['description']}",
                item_type='command',
                metadata={
                    'category': cmd_info['description'],
                    'action_type': action_type,
                    'command': cmd_info['command'],
                    'guard_message': cmd_info.get('guard_message'),
                    'deep_only': True,
                }
            ))

        return items

    def _estimate_command_size(self, command_name: str) -> int:
        """Estimate the size that can be freed by a command."""
        if command_name == 'docker_prune':
            # Try to get docker system df
            output = run_command(['docker', 'system', 'df', '--format', '{{.Reclaimable}}'])
            if output:
                return self._parse_size_output(output)
        elif command_name == 'go_modcache':
            go_mod_path = expand_user_path("~/go/pkg/mod")
            if go_mod_path.exists():
                return get_directory_size(go_mod_path)
        elif command_name == 'pip_cache_purge':
            output = run_command(['pip3', 'cache', 'info'])
            if output:
                # Parse "Size: X.X GB" from output
                for line in output.split('\n'):
                    if 'Size:' in line:
                        return self._parse_size_output(line.split(':')[-1].strip())
        return 0

    def _parse_size_output(self, size_str: str) -> int:
        """Parse size string like '1.5GB' or '500MB' to bytes."""
        size_str = size_str.strip().upper()
        try:
            # Remove any non-alphanumeric prefix
            import re
            match = re.search(r'([\d.]+)\s*(B|KB|MB|GB|TB)', size_str)
            if match:
                value = float(match.group(1))
                unit = match.group(2)
                multipliers = {'B': 1, 'KB': 1024, 'MB': 1024**2, 'GB': 1024**3, 'TB': 1024**4}
                return int(value * multipliers.get(unit, 1))
        except (ValueError, AttributeError):
            pass
        return 0

    def clean(self, items: List[CleanupItem], dry_run: bool = True, deep: bool = False, force: bool = False) -> tuple[int, int]:
        """Delete development tool artifacts."""
        cleaned = 0
        freed = 0

        for item in items:
            action_type = item.metadata.get('action_type', 'delete_directory') if item.metadata else 'delete_directory'

            # Handle command-based cleanup
            if action_type in ('run_command', 'run_command_with_guard'):
                command = item.metadata.get('command', [])
                guard_message = item.metadata.get('guard_message')

                if dry_run:
                    print(f"   [DRY RUN] Would run: {' '.join(command)}")
                    cleaned += 1
                    freed += item.size
                else:
                    # For guarded commands, require confirmation
                    if action_type == 'run_command_with_guard' and guard_message:
                        if not confirm_guarded_action(guard_message, force=force):
                            print(f"   Skipped: {item.description}")
                            continue

                    success, message = run_command_with_status(command, timeout=300)
                    if success:
                        print(f"   Ran: {' '.join(command)}")
                        cleaned += 1
                        freed += item.size
                    else:
                        print(f"   Failed: {' '.join(command)} - {message}")
                continue

            # Handle directory deletion
            if item.path is None:
                continue

            # Re-validate before deletion
            is_safe, reason = validate_cleanup_path(item.path, deep=deep)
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
