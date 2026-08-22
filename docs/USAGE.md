# Usage — eSim Tool Manager

> Note: The command outputs in this document are examples and may differ
> depending on the installed Ubuntu version and available tools.

## Installation

```bash
git clone <your-repo-url>
cd esim-tool-manager
pip install -e .
```

This registers the `esim-tool` command via the `pyproject.toml` entry point.
If you'd rather not install it, every command also works as:

```bash
PYTHONPATH=src python3 -m esim_tool_manager.cli.main <command>
```

## Commands

### `esim-tool list`
Quick view of system info and tool status.

```
$ esim-tool list
eSim Tool Manager
-----------------
OS:           Linux
Distro:       Ubuntu 24.04
Architecture: x86_64
Python:       3.12.3

Tools:
ngspice       Missing   -
kicad         Missing   -
ghdl          Missing   -
verilator     Missing   -
openmodelica  Missing   -
```

### `esim-tool check`
Detailed compatibility table. Exit code `1` if anything needs attention
(useful for scripting/CI).

```
$ esim-tool check
eSim Tool Compatibility Check
==============================

Tool          Status   Installed  Required     Notes
----------------------------------------------------
ngspice       Missing  -          TODO_VERIFY  Not found on PATH or check command failed
...

0/5 tools OK.
```

### `esim-tool install [tool] [--dry-run] [--yes]`
Installs missing/outdated tools using the command defined in
`config/tools.yaml` for the current platform.

```bash
esim-tool install --dry-run          # preview every action, run nothing
esim-tool install ngspice --dry-run  # preview a single tool
esim-tool install                    # install all, with a confirmation prompt per tool
esim-tool install --yes              # install all, no prompts (use with care)
```

Each run writes a full log to `logs/<timestamp>.log`.

### `esim-tool doctor`
The single command to run for a full picture — this is the intended demo.

```
$ esim-tool doctor
eSim Environment Health Check
==============================

OS:           Linux
Distro:       Ubuntu 24.04
Architecture: x86_64
Python:       3.12.3

Tool          Status   Installed  Required     Notes
----------------------------------------------------
ngspice       Missing  -          TODO_VERIFY  Not found on PATH or check command failed
...

Tools OK:      0/5
Missing:       ngspice, kicad, ghdl, verilator, openmodelica

Overall Health: NEEDS ATTENTION
Run 'esim-tool install' to fix missing/outdated tools.
```

## Adding a new tool

Edit `config/tools.yaml` — no code changes needed:

```yaml
  - name: mytool
    description: "What it's for"
    check_cmd: "mytool --version"
    version_regex: "mytool ([0-9.]+)"
    min_version: "1.0"
    install_cmd:
      apt: "sudo apt install -y mytool"
```

## Running tests

```bash
pip install pytest
pytest tests/ -v
```
