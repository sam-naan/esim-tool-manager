import pytest

from esim_tool_manager.core.tool_registry import load_registry


def test_load_registry_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_registry(tmp_path / "does_not_exist.yaml")


def test_load_registry_valid_entries(tmp_path):
    config = tmp_path / "tools.yaml"
    config.write_text(
        """
tools:
  - name: fakespice
    description: "a fake tool"
    check_cmd: "fakespice -v"
    version_regex: "fakespice-([0-9.]+)"
    min_version: "1.0"
    install_cmd:
      apt: "sudo apt install -y fakespice"
"""
    )
    specs = load_registry(config)
    assert len(specs) == 1
    assert specs[0].name == "fakespice"
    assert specs[0].install_cmd["apt"] == "sudo apt install -y fakespice"


def test_load_registry_missing_required_field_raises(tmp_path):
    config = tmp_path / "tools.yaml"
    config.write_text(
        """
tools:
  - name: fakespice
    description: "a fake tool"
    check_cmd: "fakespice -v"
    # version_regex and min_version missing
"""
    )
    with pytest.raises(ValueError):
        load_registry(config)


def test_load_registry_empty_tools_list(tmp_path):
    config = tmp_path / "tools.yaml"
    config.write_text("tools: []\n")
    specs = load_registry(config)
    assert specs == []


def test_real_registry_loads_and_has_expected_tools():
    """Sanity check against the actual shipped config/tools.yaml."""
    from pathlib import Path

    repo_config = Path(__file__).resolve().parents[1] / "config" / "tools.yaml"
    specs = load_registry(repo_config)
    names = {s.name for s in specs}
    assert {"ngspice", "kicad", "ghdl", "verilator", "openmodelica"} <= names
