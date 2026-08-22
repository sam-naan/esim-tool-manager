# A → Z testing plan

## Phase 0 — Understand what you already have

Your ZIP currently contains:

```text
src/
  cli/
  core/
  platform/
  logging_utils/

config/
  tools.yaml

tests/
  test_system_info.py
  test_tool_manager.py
  test_install.py
  test_tool_registry.py

docs/
README.md
CHANGELOG.md
pyproject.toml
```

You already have these commands:

```text
esim-tool list
esim-tool check
esim-tool install
esim-tool doctor
```

And your tests contain **19 test functions**.

So don't rewrite the application yet.

---

# Phase 1 — Install the environment

## Step 1: Check Windows

Open **PowerShell** in VS Code or Windows Terminal.

Run:

```powershell
winver
```

Then:

```powershell
wsl --status
```

If WSL isn't installed:

```powershell
wsl --install
```

Restart Windows if requested. Microsoft documents this as the standard WSL installation route. ([Microsoft Learn][2])

Then:

```powershell
wsl
```

You should get an Ubuntu terminal.

---

# Phase 2 — Set up Ubuntu

Inside Ubuntu:

```bash
sudo apt update
sudo apt upgrade -y
```

Check:

```bash
cat /etc/os-release
uname -m
python3 --version
```

Your application requires Python **3.10+**, according to your `pyproject.toml`.

Also install development basics:

```bash
sudo apt install -y git python3 python3-pip python3-venv
```

Check:

```bash
git --version
python3 --version
pip3 --version
```

Python's official documentation confirms that virtual environments can be created with `python -m venv`. ([Python documentation][3])

---

# Phase 3 — Put the project inside Ubuntu

Don't test the Linux/apt functionality only from Windows.

Copy/extract your project into your WSL home directory.

For example:

```bash
cd ~
mkdir -p projects
cd projects
```

Then get your project there.

When your project is present:

```bash
cd ~/projects/esim-tool-manager
```

Check:

```bash
ls
```

You should see:

```text
README.md
pyproject.toml
src
tests
config
docs
logs
```

---

# Phase 4 — Create a clean Python environment

Inside the project:

```bash
python3 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Your terminal should now show something like:

```text
(.venv)
```

Upgrade packaging tools:

```bash
python -m pip install --upgrade pip setuptools wheel
```

Install your project:

```bash
pip install -e .
```

This should install your `PyYAML` dependency and register:

```bash
esim-tool
```

Check:

```bash
which esim-tool
```

Then:

```bash
esim-tool --help
```

### PASS condition

You should see the CLI help instead of a Python traceback.

---

# Phase 5 — Test the Python package itself

Run:

```bash
python -m esim_tool_manager.cli.main
```

Then:

```bash
esim-tool
```

Your project intentionally defaults to the `list` command when no command is supplied.

Both should work.

---

# Phase 6 — Test OS detection

Run:

```bash
esim-tool list
```

Expected structure:

```text
eSim Tool Manager
-----------------
OS:           Linux
Distro:       Ubuntu ...
Architecture: x86_64
Python:       3.x

Tools:
...
```

Now independently verify:

```bash
uname -m
python3 --version
cat /etc/os-release
```

Compare the results.

### Check

Your program must correctly identify:

* Linux
* Ubuntu
* Ubuntu version
* architecture
* Python version

This validates `system_info.py`.

---

# Phase 7 — Test the tool registry

Your registry is:

```text
config/tools.yaml
```

Run:

```bash
esim-tool list
```

It should discover all five registered tools:

```text
ngspice
kicad
ghdl
verilator
openmodelica
```

You can also inspect:

```bash
cat config/tools.yaml
```

### Very important

At the moment your registry contains:

```text
min_version: TODO_VERIFY
```

for all five tools.

That means your program **cannot genuinely prove version compatibility yet**.

Your logic deliberately treats `TODO_VERIFY` as:

> installed = acceptable, but minimum version is not verified.

That's reasonable during development, but **do not leave this as your final submission without explaining it**.

---

# Phase 8 — Test `check`

Run:

```bash
esim-tool check
```

You will probably initially see several:

```text
Missing
```

That's completely fine.

The important test is whether the program correctly distinguishes:

```text
OK
Missing
Outdated
Unknown
```

---

# Phase 9 — Test the actual version parser

Your tests already cover this, but manually verify the edge cases.

Your code is supposed to handle:

```text
2.10 > 2.9
2.5 == 2.5.0
2.5.1 > 2.5
```

and not incorrectly compare them lexicographically.

Run:

```bash
pytest tests/test_tool_manager.py -v
```

If `pytest` isn't installed:

```bash
pip install pytest
```

Then:

```bash
pytest tests/test_tool_manager.py -v
```

You want:

```text
PASSED
PASSED
PASSED
...
```

with no failures.

---

# Phase 10 — Run ALL automated tests

Now run:

```bash
pytest tests/ -v
```

Your repository currently contains 19 test functions, so you should expect approximately:

```text
19 passed
```

The exact number can change if you've edited the tests.

This is one of the most important screenshots you can capture for your submission.

### Also run:

```bash
pytest tests/ -q
```

You want a clean final result.

---

# Phase 11 — Test failure handling

This is extremely important for your project because a good tool manager shouldn't crash when something goes wrong.

## Test missing tool

Temporarily use a fake tool in `tools.yaml`, for example:

```yaml
- name: fake-tool
  description: "Testing"
  check_cmd: "this-command-does-not-exist"
  version_regex: "fake ([0-9.]+)"
  min_version: "1.0"
  install_cmd:
    apt: "sudo apt install -y fake-tool"
```

Then run:

```bash
esim-tool check
```

Expected:

```text
fake-tool    Missing
```

Remove the fake entry afterward.

---

# Phase 12 — Test `Unknown`

You want to prove that your program can distinguish:

> tool exists, but the version output isn't understood.

Create a temporary test tool or modify the regex temporarily so it doesn't match.

Then:

```bash
esim-tool check
```

Expected status:

```text
Unknown
```

Restore the original configuration.

This demonstrates the `UNKNOWN` branch in your code.

---

# Phase 13 — Test the registry validation

Your tests already test malformed configurations.

Run:

```bash
pytest tests/test_tool_registry.py -v
```

This verifies cases such as:

* nonexistent config
* malformed tool
* missing required field
* empty tools list
* real registry

This is good evidence for code quality.

---

# Phase 14 — Test `install --dry-run`

This is one of your most important manual tests.

Run:

```bash
esim-tool install ngspice --dry-run
```

It should **show the command but not actually install anything**.

Then run:

```bash
esim-tool install --dry-run
```

This tests all registered tools.

### IMPORTANT

Check that nothing changed:

```bash
which ngspice
```

before and after.

If it was missing before and remains missing, that's expected.

This proves your `dry-run` protection works.

---

# Phase 15 — Test real installation

Now you can test the actual installer with a **safe, ordinary package from your registry**, such as the package you have verified in your Ubuntu environment.

First:

```bash
esim-tool check
```

Select one missing tool.

Then:

```bash
esim-tool install <tool-name>
```

Your program should:

```text
check current status
↓
see Missing
↓
display installation command
↓
ask permission
↓
install
↓
check again
↓
report result
```

Then manually verify the executable:

```bash
which <tool>
```

and its version using its real version command.

### Then run:

```bash
esim-tool check
```

The status should change from:

```text
Missing
```

to:

```text
OK
```

This is your strongest proof that installation actually works.

---

# Phase 16 — Test `--yes`

Now test:

```bash
esim-tool install <tool> --yes
```

It should not ask:

```text
Proceed? [y/N]
```

This tests unattended operation.

---

# Phase 17 — Test installation failure

You need one deliberately failing test.

Do **not** use a destructive command.

Use a temporary registry entry such as:

```yaml
install_cmd:
  apt: "sudo apt install -y package-that-does-not-exist-for-testing"
```

Run:

```bash
esim-tool install fake-tool --yes
```

Expected behavior:

```text
installation failed
```

but **the entire program should not crash**.

Then remove the temporary entry.

This validates your error handling.

---

# Phase 18 — Test unsupported platform

Because your implementation is Linux-only, this needs to be explicitly tested/documented.

Your Python code has:

```python
get_platform_handler()
```

which returns `None` outside Linux.

The easiest way to test the logic without actually switching operating systems is through a unit test/mock.

You already have:

```text
test_install_reports_no_handler
```

Run:

```bash
pytest tests/test_install.py -v
```

You should see that test pass.

Your final README should clearly say:

```text
Supported platform:
Linux / apt

Windows and macOS:
Future work
```

Do not claim cross-platform support when the code doesn't provide it.

---

# Phase 19 — Test logging

Run:

```bash
esim-tool install ngspice --dry-run
```

Then:

```bash
ls -lah logs/
```

You should see a timestamped log:

```text
2026-08-19_....log
```

Open it:

```bash
cat logs/<filename>.log
```

Check for entries such as:

```text
INFO
DEBUG
```

Run another command.

Verify a new log is created.

This proves:

```text
Every run → timestamped log
```

which is one of the strongest parts of your implementation.

---

# Phase 20 — Test `doctor`

This should be your **main demo command**.

Run:

```bash
esim-tool doctor
```

You want:

```text
eSim Environment Health Check

OS: ...
Distro: ...
Architecture: ...
Python: ...

Tool    Status    Installed    Required
...

Tools OK: ...
Missing: ...

Overall Health: NEEDS ATTENTION
```

Then after installing enough verified tools:

```bash
esim-tool doctor
```

and verify the status changes.

This is the command I would demonstrate to the FOSSEE evaluator.

---

# Phase 21 — Test the most important feature of your design

Your PRD says:

> Adding a new tool should require only a registry entry, not Python code.

You **must demonstrate this**.

This is your "creativity" feature.

Create a temporary registry entry:

```yaml
- name: python
  description: "Python runtime"
  check_cmd: "python3 --version"
  version_regex: "Python ([0-9]+\\.[0-9]+)"
  min_version: "3.10"
```

Run:

```bash
esim-tool check
```

If it discovers Python without changing Python code, you have demonstrated:

**config-driven extensibility.**

Then remove/revise that temporary entry according to your final registry design.

This is a very strong demonstration.

---

# Phase 22 — Test clean installation from scratch

This is the test you absolutely should not skip.

Pretend you are an evaluator who knows nothing about your project.

From a clean environment:

```bash
git clone <your-github-repository>
cd esim-tool-manager
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
esim-tool doctor
```

Then follow **only the README**.

Don't look at your source code.

If you can successfully get the project running only from your README instructions, your documentation is good.

If you get stuck, fix the README.

---

# Phase 23 — Git verification

Inside the project:

```bash
git status
```

Make sure you haven't accidentally included:

```text
.venv/
__pycache__/
*.pyc
```

Check:

```bash
git status --ignored
```

Your `.gitignore` should handle those.

Then:

```bash
git add .
git status
```

Inspect exactly what you're about to commit.

Then:

```bash
git commit -m "feat: complete eSim automated tool manager prototype"
```

---

# Phase 24 — Final repository audit

Before submitting, inspect:

```text
README.md
pyproject.toml
config/tools.yaml
src/
tests/
docs/ARCHITECTURE.md
docs/USAGE.md
CHANGELOG.md
```

Make sure there are **no fake claims** like:

```text
Windows supported
automatic updates supported
all eSim dependencies verified
```

unless you actually implemented and tested them.

Your current code does **not** implement automatic updates even though `update_cmd` exists in the YAML. Your architecture document correctly lists this as future work. Keep it that way.

---

# Phase 25 — Fix the biggest issue in your current project

This is the most important thing I noticed.

Your current:

```text
config/tools.yaml
```

has:

```text
min_version: "TODO_VERIFY"
```

for:

```text
ngspice
kicad
ghdl
verilator
openmodelica
```

Your README and architecture document correctly admit this.

For a final submission, you should **verify the actual versions/requirements from the real eSim source/install procedure** rather than submitting guessed minimum versions. The official eSim repository contains the current source/install information, so use that as your evidence. ([GitHub][1])

This is where your project changes from:

> "AI generated demo"

to:

> "I actually investigated eSim's toolchain and built a manager around verified requirements."

That difference matters.

---

# Your final testing checklist

Before August 23, you should be able to tick every one:

```text
[ ] Python installed
[ ] Git installed
[ ] WSL/Ubuntu available
[ ] Project cloned
[ ] Virtual environment created
[ ] pip install -e . works
[ ] esim-tool --help works
[ ] esim-tool list works
[ ] esim-tool check works
[ ] Version comparison tests pass
[ ] Missing tool detection tested
[ ] Unknown version tested
[ ] Registry validation tested
[ ] install --dry-run tested
[ ] Real installation tested
[ ] --yes tested
[ ] Installation failure tested
[ ] Logging tested
[ ] doctor tested
[ ] Config-only new tool test completed
[ ] pytest tests/ -v passes
[ ] README tested from clean environment
[ ] Tool versions/requirements verified
[ ] No TODO_VERIFY left without an explicit justification
[ ] Git status clean
[ ] Private GitHub repository ready
[ ] Required reviewers/users added
[ ] Final documentation checked
[ ] Submission email prepared
```

## One more thing: don't test everything at once

Do it in this order:

**Environment → install project → unit tests → CLI → registry → check → dry-run → real install → failure handling → logging → doctor → clean-install test → GitHub → submission.**

That order will make it much easier to find exactly where a failure comes from.

And based on the ZIP I inspected, **your first command right now should be to set up WSL/Ubuntu and then run the project under a Python virtual environment**. VS Code itself is only the editor; the actual Linux/Python environment is what your current implementation needs. Microsoft documents WSL as the way to run Ubuntu and Bash tooling directly on Windows. ([Microsoft Learn][2])

[1]: https://github.com/FOSSEE/eSim?utm_source=chatgpt.com "GitHub - FOSSEE/eSim: This repository contain source code for new flow of FreeEDA now know as eSim · GitHub"
[2]: https://learn.microsoft.com/en-us/windows/wsl/install?utm_source=chatgpt.com "Install WSL | Microsoft Learn"
[3]: https://docs.python.org/3.13/using/windows.html?utm_source=chatgpt.com "4. Using Python on Windows — Python 3.13.15 documentation"
