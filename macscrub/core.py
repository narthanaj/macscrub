"""Core utilities for MacScrub."""

import os
import sys
import socket
import shutil
import subprocess
from pathlib import Path
from typing import Optional


def check_sudo():
    """Ensure the script is running with root privileges."""
    if os.geteuid() != 0:
        sys.exit("Error: This tool requires sudo privileges. Run with: sudo macscrub")


def format_size(bytes_size: int) -> str:
    """Format byte size to human-readable string."""
    if bytes_size < 0:
        return "0 B"

    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            if unit == 'B':
                return f"{bytes_size} {unit}"
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} PB"


def get_directory_size(path: Path) -> int:
    """Calculate total size of a directory recursively."""
    total = 0
    try:
        if path.is_file():
            return path.stat().st_size
        for entry in path.rglob('*'):
            if entry.is_file():
                try:
                    total += entry.stat().st_size
                except (OSError, PermissionError):
                    pass
    except (OSError, PermissionError):
        pass
    return total


def get_file_size(path: Path) -> int:
    """Get size of a single file."""
    try:
        return path.stat().st_size
    except (OSError, PermissionError):
        return 0


def run_command(cmd: list, capture_output: bool = True) -> Optional[str]:
    """Run a shell command and return output."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=capture_output,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            return result.stdout.strip() if capture_output else ""
        return None
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return None


def run_command_with_status(cmd: list, timeout: int = 120) -> tuple[bool, str]:
    """Run a shell command and return (success, output/error)."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        output = result.stdout.strip() if result.stdout else ""
        error = result.stderr.strip() if result.stderr else ""
        if result.returncode == 0:
            return True, output or "Success"
        return False, error or f"Exit code: {result.returncode}"
    except subprocess.TimeoutExpired:
        return False, "Command timed out"
    except FileNotFoundError:
        return False, f"Command not found: {cmd[0]}"
    except OSError as e:
        return False, str(e)


def confirm_action(message: str, item_count: int, total_size: int) -> bool:
    """Prompt user to confirm a destructive action."""
    print(f"\n\u26a0\ufe0f  {message}")
    print(f"   About to delete {format_size(total_size)} across {item_count} items")

    try:
        response = input("Are you sure? (y/n): ").strip().lower()
        return response in ('y', 'yes')
    except (EOFError, KeyboardInterrupt):
        print("\nOperation cancelled.")
        return False


def expand_user_path(path: str) -> Path:
    """Expand ~ in paths and return Path object."""
    return Path(os.path.expanduser(path))


def check_connectivity(timeout: int = 5) -> bool:
    """Check internet connectivity via DNS lookup."""
    try:
        socket.setdefaulttimeout(timeout)
        socket.gethostbyname("dns.google")
        return True
    except (socket.gaierror, socket.timeout, OSError):
        return False


def check_tool_available(tool_name: str) -> bool:
    """Check if a CLI tool exists in PATH."""
    return shutil.which(tool_name) is not None


def confirm_guarded_action(guard_message: str, force: bool = False) -> bool:
    """Special confirmation for destructive commands."""
    if force:
        return True

    print(f"\n\u26a0\ufe0f  WARNING: {guard_message}")

    try:
        response = input("Type 'yes' to confirm: ").strip().lower()
        return response == 'yes'
    except (EOFError, KeyboardInterrupt):
        print("\nOperation cancelled.")
        return False
