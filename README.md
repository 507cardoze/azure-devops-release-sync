# azure-devops-release-sync

CLI tool + Claude Code skill to sync Azure DevOps Classic Release pipeline definitions — tasks and variable groups — from a source (example) pipeline to one or more target pipelines.

## What it does

- Copies `workflowTasks` from every stage of a source release into the matching stages of a target release
- Aligns variable groups at definition and stage level to match the source
- Replaces file extensions in task inputs (e.g. `.yml` → `.yaml`) across all stages
- Preserves pipeline variables and agent pool settings of the target
- Stages that exist in the target but not in the source are left untouched

## Requirements

- Python 3.9+
- Azure DevOps Personal Access Token with **Release (Read & Write)** permission
- Claude Code (optional, for the `/sync-release` skill)

## Installing Python

> Skip this section if you already have Python 3.9+ installed.  
> Verify with: `python3 --version`

**macOS**
```bash
# Option A — Homebrew (recommended)
brew install python

# Option B — official installer
# Download from https://www.python.org/downloads/macos/
```

**Windows**
```powershell
# Option A — winget
winget install Python.Python.3.12

# Option B — official installer
# Download from https://www.python.org/downloads/windows/
# Check "Add Python to PATH" during installation
```

**Linux (Debian / Ubuntu)**
```bash
sudo apt update && sudo apt install -y python3 python3-pip
```

**Linux (RHEL / Fedora)**
```bash
sudo dnf install -y python3
```

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/azure-devops-release-sync.git
cd azure-devops-release-sync

# Install the Claude Code skill (optional)
bash install-skill.sh
```

Restart Claude Code after running the installer.

## Usage

### Python script (direct)

```bash
python3 sync_release_pipeline.py \
  --source <SOURCE_ID> \
  --target <TARGET_ID> \
  --org <YOUR_ORG> \
  --project "<YOUR_PROJECT>" \
  --pat <YOUR_PAT>
```

### Environment variables (alternative to flags)

```bash
export AZURE_DEVOPS_PAT=your_token
export AZURE_DEVOPS_ORG=your_org
export AZURE_DEVOPS_PROJECT="Your Project"

python3 sync_release_pipeline.py --source <SOURCE_ID> --target <TARGET_ID>
```

### Claude Code skill

After installing, use the `/sync-release` command directly in Claude Code chat:

```
/sync-release --source <SOURCE_ID> --target <TARGET_ID>
/sync-release --source <SOURCE_ID> --target <TARGET_ID> --dry-run
/sync-release --source <SOURCE_ID> --target <TARGET_ID> --skip-tasks
/sync-release --source <SOURCE_ID> --target <TARGET_ID> --skip-vgroups
```

## Options

| Flag | Default | Description |
|---|---|---|
| `--source` | required | Release definition ID to copy from |
| `--target` | required | Release definition ID to update |
| `--org` | `AZURE_DEVOPS_ORG` env | Azure DevOps organization |
| `--project` | `AZURE_DEVOPS_PROJECT` env | Azure DevOps project name |
| `--pat` | `AZURE_DEVOPS_PAT` env | Personal Access Token |
| `--ext-from` | `.yml` | File extension to replace in task inputs |
| `--ext-to` | `.yaml` | Replacement file extension |
| `--skip-tasks` | false | Skip task sync, only update variable groups |
| `--skip-vgroups` | false | Skip variable groups, only update tasks |
| `--dry-run` | false | Show planned changes without applying them |

## Files

| File | Description |
|---|---|
| `sync_release_pipeline.py` | Main Python script |
| `sync-release.skill.md` | Claude Code skill definition |
| `install-skill.sh` | Installer for the Claude Code skill |
