"""Safety validation and allowlist for MacScrub."""

import fnmatch
import os
from pathlib import Path
from typing import List


# Protected paths that should NEVER be deleted
PROTECTED_PATTERNS = [
    "/System/*",
    "/usr/*",
    "/bin/*",
    "/sbin/*",
    "/private/var/db/*",
    "/Library/Extensions/*",
    "/Library/Frameworks/*",
    "/Applications/*.app/Contents/MacOS/*",
    "*.kext",
    "*.framework/Versions/*/Resources/*",
]

# Protected keywords - paths containing these are blocked
PROTECTED_KEYWORDS = [
    "kernel",
    "boot",
    "firmware",
    "launchd",
    "dyld",
    "codesign",
]

# Identity-critical paths that should NEVER be deleted (even in deep mode)
IDENTITY_PROTECTED_PATHS = [
    "~/.ssh",
    "~/.gnupg",
    "~/.aws",
    "~/.azure",
    "~/.kube/config",
    "~/.config/gcloud",
    "~/Documents",
    "~/Projects",
    "~/Desktop",
    "~/Downloads",
    "~/.gitconfig",
    "~/.netrc",
    "~/.npmrc",
    "~/.pypirc",
]

# Allowed cleanup directories - only these base paths are permitted for cleanup
ALLOWED_CLEANUP_PATHS = [
    "~/Library/Caches",
    "~/Library/Logs",
    "~/.Trash",
    "/Library/Caches",
    "/Library/Logs",
    "/var/log",
    "/private/var/log",
    "~/Library/Developer/Xcode/DerivedData",
    "~/Library/Developer/Xcode/iOS DeviceSupport",
    "~/Library/Developer/Xcode/watchOS DeviceSupport",
    "~/Library/Developer/Xcode/tvOS DeviceSupport",
    "~/Library/Developer/Xcode/Archives",
    "~/Library/Developer/CoreSimulator/Caches",
    "~/.docker",
    "~/.npm/_cacache",
    "~/.cache/pip",
    "/usr/local/var/homebrew/linked",
    "~/Library/Containers/com.docker.docker/Data",
]

# Additional paths allowed only in deep mode
DEEP_ALLOWED_CLEANUP_PATHS = [
    "~/.npm",
    "~/.gradle/caches",
    "~/.m2/repository",
    "~/.cargo/registry",
    "~/go/pkg/mod",
    "~/Library/Caches/Yarn",
    "~/Library/Caches/pypoetry",
    "~/.android/avd",
    "~/Library/Android/sdk/system-images",
]


def is_path_protected(path: Path) -> bool:
    """Check if a path matches any protected patterns."""
    path_str = str(path.resolve())

    # Check against protected patterns
    for pattern in PROTECTED_PATTERNS:
        if fnmatch.fnmatch(path_str, pattern):
            return True

    # Check for protected keywords in path
    path_lower = path_str.lower()
    for keyword in PROTECTED_KEYWORDS:
        if keyword in path_lower:
            return True

    return False


def is_identity_path(path: Path) -> bool:
    """Check if a path is identity-critical and should never be deleted."""
    path_resolved = str(path.resolve())

    for identity_path in IDENTITY_PROTECTED_PATHS:
        identity_expanded = str(Path(os.path.expanduser(identity_path)).resolve())
        if path_resolved == identity_expanded or path_resolved.startswith(identity_expanded + os.sep):
            return True

    return False


def is_path_allowed(path: Path, deep: bool = False) -> bool:
    """Check if a path is within allowed cleanup directories."""
    path_resolved = str(path.resolve())

    # Check standard allowed paths
    for allowed in ALLOWED_CLEANUP_PATHS:
        allowed_expanded = str(Path(os.path.expanduser(allowed)).resolve())
        if path_resolved.startswith(allowed_expanded):
            return True

    # Check deep-mode-only paths if deep is enabled
    if deep:
        for allowed in DEEP_ALLOWED_CLEANUP_PATHS:
            allowed_expanded = str(Path(os.path.expanduser(allowed)).resolve())
            if path_resolved.startswith(allowed_expanded):
                return True

    return False


def validate_cleanup_path(path: Path, deep: bool = False) -> tuple[bool, str]:
    """
    Validate that a path is safe to delete.

    Args:
        path: The path to validate
        deep: Whether deep cleanup mode is enabled

    Returns:
        tuple of (is_safe, reason)
    """
    if not path.exists():
        return False, "Path does not exist"

    # Check if path is protected
    if is_path_protected(path):
        return False, f"Protected path: {path}"

    # Check if path is identity-critical (even in deep mode)
    if is_identity_path(path):
        return False, f"Identity-protected path: {path}"

    # For non-snapshot operations, check if within allowed directories
    # (snapshots are handled specially by tmutil)
    if is_path_allowed(path, deep=deep):
        return True, "Path is within allowed cleanup directory"

    return False, f"Path not in allowed cleanup list: {path}"


def get_allowed_paths(deep: bool = False) -> List[str]:
    """Return list of allowed cleanup paths for documentation."""
    paths = ALLOWED_CLEANUP_PATHS.copy()
    if deep:
        paths.extend(DEEP_ALLOWED_CLEANUP_PATHS)
    return paths
