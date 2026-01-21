# MacScrub

A modular CLI tool for safely cleaning up macOS system files.

## Features

- **Modular architecture** - Five specialized cleanup modules
- **Safety-first design** - Protects system files, credentials, and identity-critical data
- **Analyze before clean** - Preview what will be deleted before taking action
- **Dry-run mode** - Simulate cleanup without deleting anything
- **Deep cleanup mode** - Aggressive cleaning for re-downloadable items (optional)
- **No dependencies** - Pure Python, no external packages required

## Cleanup Modules

| Module | Description |
|--------|-------------|
| `timemachine` | Time Machine local snapshots |
| `caches` | System and user caches (browser, app, system) |
| `logs` | System and application logs |
| `devops` | Developer tools (Xcode, Docker, npm, pip, etc.) |
| `trash` | User trash across all volumes |

## Installation

### Via Homebrew (Recommended)

```bash
brew tap narthanaj/macscrub
brew install macscrub
```

### Via pip

```bash
pip install macscrub
```

### From Source

```bash
git clone https://github.com/narthanaj/macscrub.git
cd macscrub
pip install -e .
```

## Usage

MacScrub requires sudo privileges to access system directories.

### Analyze (Default)

Scan and show space usage report:

```bash
sudo macscrub --analyze
```

### Deep Analysis

Include re-downloadable items (npm, pip, Homebrew caches, etc.):

```bash
sudo macscrub --analyze --deep
```

### Dry Run

Simulate cleanup to see what would be deleted:

```bash
sudo macscrub --clean --dry-run
```

### Clean

Execute the cleanup:

```bash
sudo macscrub --clean
```

### Deep Clean

Aggressive cleanup including package manager caches:

```bash
sudo macscrub --clean --deep
```

### Run Specific Module

```bash
sudo macscrub --module devops --analyze
sudo macscrub --module caches --clean --dry-run
```

### Force Mode (Skip Confirmations)

```bash
sudo macscrub --clean --force
```

## What Gets Cleaned

### Standard Mode
- System and user caches
- Application logs
- Time Machine local snapshots
- Xcode derived data and device support
- Docker build cache
- Trash

### Deep Mode (Additional)
- npm cache and node_modules
- pip cache
- Homebrew cache
- Gradle/Maven caches
- Cargo registry
- Go module cache
- Android emulators and system images

## What's Protected

MacScrub will **never** delete:

- System files (`/System`, `/usr`, `/bin`, `/sbin`)
- Kernel extensions (`.kext`)
- Frameworks
- SSH keys (`~/.ssh`)
- GPG keys (`~/.gnupg`)
- Cloud credentials (`~/.aws`, `~/.azure`, `~/.kube/config`)
- Git configuration
- User documents, projects, and downloads

## Requirements

- macOS (tested on macOS 13+)
- Python 3.9+
- sudo privileges

## License

MIT License - see [LICENSE](LICENSE) for details.

## Author

Narthana J
