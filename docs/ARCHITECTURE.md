# Architecture — eSim Tool Manager

## 1. Problem & Scope

eSim depends on external tools (Ngspice, KiCad, GHDL, Verilator, OpenModelica) that
must be present, correctly versioned, and mutually compatible for the eSim GUI
and its sub-modules to work. This project automates detecting, checking, and
installing those tools, and reports overall environment health in one command.

**In scope (this submission):** OS detection, declarative tool registry, status/
version checking, guarded installation, structured logging, combined health
report (`doctor`).

**Explicitly out of scope (documented as future work):** automatic updates,
Windows/macOS support, a GUI, containerized distribution.

## 2. High-Level Flow

```
                         ┌────────────┐
                         │    CLI     │   list / check / install / doctor
                         └─────┬──────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                         Core Engine                             │
│                                                                 │
│     tool_registry  → loads config/tools.yaml                    │
│     tool_manager   → check_tool / install_tool orchestration    │
│     system_info    → OS/distro/arch/Python detection            │
└─────────────────────────────────┬───────────────────────────────┘
                                  │
                            ┌─────▼──────┐
                            │ Platform   │   maps "install this tool" → the exact
                            │ Layer      │   shell command for this OS's package
                            │ (Linux/apt)│   manager. Only predefined commands run.
                            └─────┬──────┘
                                  │
                            ┌─────▼──────┐
                            │  System    │   subprocess.run(...) — the only place
                            │  Commands  │   that actually touches the OS
                            └────────────┘

                            ┌────────────┐
                            │            │   every core/CLI action is logged to
                            │   Logger   │   logs/<timestamp>.log (file) + console
                            │            │
                            └────────────┘
```

## 3. Module Responsibilities

| Module | Responsibility |
|---|---|
| `cli/main.py` | Argument parsing, command dispatch, output formatting. No business logic. |
| `core/system_info.py` | Detects OS, distro (via `/etc/os-release`), architecture, Python version. |
| `core/tool_registry.py` | Loads and validates `config/tools.yaml` into `ToolSpec` objects. Fails loudly on malformed entries rather than skipping them silently. |
| `core/tool_manager.py` | `check_tool`/`check_all` — run each tool's check command, parse version, compare against minimum. `install_tool`/`install_all` — guarded installation using only registry-defined commands. |
| `platform/*` | OS-specific mapping from an abstract "package manager key" (e.g. `apt`) to whether this platform is supported. New OS support = new handler class, not changes to core logic. |
| `logging_utils/logger.py` | Configures a shared logger: DEBUG+ to a timestamped file, INFO+ to console. |

## 4. Key Design Decisions

### 4.1 Declarative tool registry (the "creativity" angle)
Tools are defined entirely in `config/tools.yaml` — name, check command, version
regex, minimum version, install/update commands per package manager. Supporting
a new tool means adding a YAML entry, not writing new Python. This was a
deliberate choice over hardcoding tool logic in Python, specifically so the
registry doubles as living documentation of exactly what eSim depends on.

### 4.2 Only predefined commands are ever executed
`install_tool` never constructs a shell string from user input or infers one —
it looks up `spec.install_cmd[handler.package_manager_key]` and runs exactly
that, via `shlex.split` (never `shell=True`). If no command is defined for the
current platform, that's reported as "unsupported," not guessed at. This bounds
the blast radius of the one part of the tool that changes the user's system.

### 4.3 Status is a first-class enum, not a string
`ToolStatus` (`OK`, `OUTDATED`, `MISSING`, `UNKNOWN`) makes every downstream
consumer (CLI tables, exit codes, `doctor`'s verdict) exhaustive-checkable
instead of comparing against ad-hoc strings.

### 4.4 Version comparison is numeric, not lexicographic
A naive string comparison would rank `"2.9"` above `"2.10"`. Versions are
parsed into integer segments and compared positionally, with missing trailing
segments treated as zero (`2.5` == `2.5.0`) and pre-release suffixes (`-rc1`)
stripped for comparison but reported in the `Notes` column rather than
silently discarded.

### 4.5 Install success is verified, not assumed
After running an install command, `install_tool` re-runs the tool's check
command rather than trusting the package manager's exit code alone — a `0`
exit code doesn't always mean the binary is now on `PATH` and at the right
version.

### 4.6 Every command's failure mode degrades gracefully
Missing registry file, malformed tool entry, tool not found, install command
undefined for this platform, install command timeout/failure — each has an
explicit, tested path that reports the problem instead of raising an
uncaught exception or hanging.

## 5. Known Limitations

- `min_version` values in `config/tools.yaml` are placeholders
  (`TODO_VERIFY`) pending confirmation against eSim's official install docs.
- Linux/apt only; other platforms report "unsupported" rather than failing silently.
- No automatic update-checking yet (`update` command is future work).
- No GUI; CLI only.

## 6. Future Work

- `update` command mirroring `install`'s guarded-execution pattern
- Windows platform handler (`choco`/`winget`)
- `--json` output mode for CI integration
- Dependency compatibility matrix between tools (e.g. a KiCad version known
  to be incompatible with a given eSim release)
