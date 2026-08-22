# eSim Tool Manager

**eSim Semester-Long Internship — Task 5: Automated Tool Manager**

## What problem this solves

eSim depends on several external tools (Ngspice, KiCad, GHDL, Verilator, OpenModelica, …). Setting these up correctly, and knowing which are missing, outdated, or incompatible, is currently a manual and error-prone process. This tool automates detecting, checking, and installing registered tools, with a single command giving a full environment health report. Automatic update functionality is planned future work.

## Features (current)

- OS / distro / architecture / Python version detection (`list`)
- Declarative tool registry (`config/tools.yaml`) — add a new tool by editing config, not code
- Tool presence + version detection via each tool's own check command
- Version compatibility comparison against a configured minimum, with
  correct numeric ordering and pre-release suffix handling (`check`)
- Guarded install of missing tools using only predefined registry
  commands, with `--dry-run` and confirmation prompt (`install`)
- Structured logging of every check/install action to `logs/`
- Combined single-command health report with overall verdict (`doctor`)

## Features (planned — see `docs/ARCHITECTURE.md` and CHANGELOG)

- Update-checking for outdated tools (stretch)

## Installation

Linux/Ubuntu with `apt` is currently supported.

```bash
git clone <your-repo-url>
cd esim-tool-manager

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e .
```

## Usage

```bash
esim-tool list
esim-tool check
esim-tool install              # all missing/outdated tools, with confirmation
esim-tool doctor                # full health report — this is the demo command
esim-tool install ngspice       # a single tool
esim-tool install --dry-run    # show what would run, without executing anything
esim-tool install --yes        # skip confirmation prompts
```

## Architecture

See `docs/ARCHITECTURE.md` for the full design document, and `docs/USAGE.md`
for command-by-command examples. In short:

```
CLI → Core Engine (tool_manager, tool_registry) → Platform Layer → System Commands
                                                 → Logger
```

Tools are never hardcoded — they're defined declaratively in `config/tools.yaml`, and only the exact commands listed there are ever executed (no arbitrary shell execution).

## Limitations (current stage)

- Minimum version thresholds in `config/tools.yaml` are marked `TODO_VERIFY` and must be confirmed against eSim's official documentation before being presented as final.
- `doctor` provides a combined environment health report with an overall health verdict.
- Linux/Ubuntu (apt) only in this stage; Windows support is future work.
- `install` runs real system commands (e.g. `sudo apt install`) when not in `--dry-run` mode — review `config/tools.yaml` before running without `--dry-run`.

## Running tests

```bash
pip install pytest
pytest tests/
```
