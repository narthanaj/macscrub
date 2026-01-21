"""CLI argument parsing and main orchestration for MacScrub."""

import argparse
import sys
from typing import List, Optional

from . import __version__
from .core import check_sudo, format_size, confirm_action, check_connectivity
from .modules import get_all_modules, get_module_by_name, get_available_module_names
from .modules.base import CleanupItem


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog='macscrub',
        description='MacScrub - macOS System Cleanup Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  sudo ./macscrub --analyze              Scan and show space usage report
  sudo ./macscrub --analyze --deep       Deep scan (includes re-downloadable items)
  sudo ./macscrub --clean --dry-run      Simulate cleanup, show what would be deleted
  sudo ./macscrub --clean --deep         Aggressive cleanup (requires re-downloads)
  sudo ./macscrub --clean --deep --force Skip all confirmation prompts (CI/CD mode)
  sudo ./macscrub --module devops        Run specific module only
        """
    )

    parser.add_argument(
        '--version',
        action='version',
        version=f'MacScrub {__version__}'
    )

    # Mode selection (mutually exclusive)
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        '--analyze',
        action='store_true',
        default=True,
        help='(Default) Scan and show space usage report'
    )
    mode_group.add_argument(
        '--clean',
        action='store_true',
        help='Execute the cleanup'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Simulate cleanup, show what would be deleted (use with --clean)'
    )

    parser.add_argument(
        '--module',
        type=str,
        choices=get_available_module_names(),
        metavar='NAME',
        help=f'Run specific module only. Available: {", ".join(get_available_module_names())}'
    )

    parser.add_argument(
        '--force',
        action='store_true',
        help='Skip confirmation prompts'
    )

    parser.add_argument(
        '--deep',
        action='store_true',
        help='Aggressive cleanup mode - deletes more items, may require re-downloads'
    )

    return parser


def print_header(deep: bool = False):
    """Print the application header."""
    print()
    if deep:
        print("MacScrub DEEP Analysis Report")
        print("=" * 29)
    else:
        print("MacScrub Analysis Report")
        print("=" * 24)
    print()


def print_module_results(module, items: List[CleanupItem]):
    """Print analysis results for a single module."""
    total_size = sum(item.size for item in items)

    print(f"{module.icon} {module.description}")

    if not items:
        print("   (nothing found)")
        print()
        return

    # Group items by category if available
    categories = {}
    for item in items:
        category = item.metadata.get('category', 'Items') if item.metadata else 'Items'
        if category not in categories:
            categories[category] = []
        categories[category].append(item)

    # Show top items (limit to avoid overwhelming output)
    shown_items = 0
    max_items_per_category = 5

    for category, cat_items in categories.items():
        cat_size = sum(i.size for i in cat_items)
        if len(categories) > 1:
            print(f"   {category}: {format_size(cat_size)}")

        for item in sorted(cat_items, key=lambda x: x.size, reverse=True)[:max_items_per_category]:
            if item.size > 0:
                prefix = "       " if len(categories) > 1 else "   "
                print(f"{prefix}{item.description}: {format_size(item.size)}")
                shown_items += 1

        remaining = len(cat_items) - max_items_per_category
        if remaining > 0:
            prefix = "       " if len(categories) > 1 else "   "
            print(f"{prefix}... and {remaining} more items")

    if len(categories) == 1:
        print(f"   Total: {format_size(total_size)}")

    print()


def print_summary(total_size: int, total_items: int):
    """Print the final summary."""
    print("-" * 35)
    print(f"Total Reclaimable: {format_size(total_size)}")
    print(f"Total Items: {total_items}")
    print()


def run_analyze(modules, deep: bool = False) -> tuple[int, int, dict]:
    """Run analysis on all modules and return results."""
    print_header(deep=deep)

    total_size = 0
    total_items = 0
    all_items = {}

    for module in modules:
        items = module.analyze(deep=deep)
        all_items[module.name] = items
        total_size += sum(item.size for item in items)
        total_items += len(items)
        print_module_results(module, items)

    print_summary(total_size, total_items)

    return total_size, total_items, all_items


def run_clean(modules, all_items: dict, dry_run: bool = True, force: bool = False, deep: bool = False) -> bool:
    """Run cleanup on all modules."""
    total_size = sum(sum(item.size for item in items) for items in all_items.values())
    total_items = sum(len(items) for items in all_items.values())

    if total_items == 0:
        print("Nothing to clean up.")
        return True

    # Confirmation unless forced or dry-run
    if not dry_run and not force:
        if not confirm_action("Cleanup operation", total_items, total_size):
            print("Operation cancelled.")
            return False

    print()
    if dry_run:
        print("DRY RUN - No files will be deleted")
        print("-" * 35)
    else:
        if deep:
            print("DEEP Cleaning up...")
        else:
            print("Cleaning up...")
        print("-" * 35)
    print()

    total_cleaned = 0
    total_freed = 0

    for module in modules:
        items = all_items.get(module.name, [])
        if not items:
            continue

        print(f"{module.icon} {module.description}")
        cleaned, freed = module.clean(items, dry_run=dry_run, deep=deep, force=force)
        total_cleaned += cleaned
        total_freed += freed
        print()

    print("-" * 35)
    if dry_run:
        print(f"Would clean: {total_cleaned} items ({format_size(total_freed)})")
    else:
        print(f"Cleaned: {total_cleaned} items ({format_size(total_freed)})")
    print()

    return True


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point for the CLI."""
    parser = create_parser()
    parsed = parser.parse_args(args)

    # Check for sudo privileges
    check_sudo()

    # Check connectivity when deep mode is used
    if parsed.deep and not parsed.dry_run:
        if not check_connectivity():
            print("\nWARNING: No internet connection detected.")
            print("Deep cleanup deletes re-downloadable items that require internet to restore.")
            print("Consider running with --dry-run first, or ensure connectivity.\n")
            if not parsed.force:
                try:
                    response = input("Continue anyway? (y/n): ").strip().lower()
                    if response not in ('y', 'yes'):
                        print("Operation cancelled.")
                        return 1
                except (EOFError, KeyboardInterrupt):
                    print("\nOperation cancelled.")
                    return 1

    # Get modules to run
    if parsed.module:
        module = get_module_by_name(parsed.module)
        if not module:
            print(f"Error: Unknown module '{parsed.module}'")
            return 1
        modules = [module]
    else:
        modules = get_all_modules()

    # Run analysis first
    total_size, total_items, all_items = run_analyze(modules, deep=parsed.deep)

    # If clean mode, perform cleanup
    if parsed.clean:
        success = run_clean(modules, all_items, dry_run=parsed.dry_run, force=parsed.force, deep=parsed.deep)
        return 0 if success else 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
