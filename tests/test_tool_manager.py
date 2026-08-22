from unittest.mock import patch, MagicMock

import pytest

from esim_tool_manager.core.tool_manager import check_tool, ToolStatus, _compare_versions
from esim_tool_manager.core.tool_registry import ToolSpec


def make_spec(min_version="1.0"):
    return ToolSpec(
        name="fakespice",
        description="test tool",
        check_cmd="fakespice -v",
        version_regex=r"fakespice-([0-9]+\.[0-9]+)",
        min_version=min_version,
    )


@patch("esim_tool_manager.core.tool_manager.subprocess.run")
def test_check_tool_ok_when_installed_and_compatible(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="fakespice-2.5\n", stderr="")
    result = check_tool(make_spec(min_version="2.0"))
    assert result.status == ToolStatus.OK
    assert result.installed_version == "2.5"


@patch("esim_tool_manager.core.tool_manager.subprocess.run")
def test_check_tool_outdated_when_below_minimum(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="fakespice-1.0\n", stderr="")
    result = check_tool(make_spec(min_version="2.0"))
    assert result.status == ToolStatus.OUTDATED


@patch("esim_tool_manager.core.tool_manager.subprocess.run")
def test_check_tool_missing_when_binary_not_found(mock_run):
    mock_run.side_effect = FileNotFoundError()
    result = check_tool(make_spec())
    assert result.status == ToolStatus.MISSING
    assert result.installed_version is None


@patch("esim_tool_manager.core.tool_manager.subprocess.run")
def test_check_tool_unknown_when_version_unparseable(mock_run):
    mock_run.return_value = MagicMock(returncode=0, stdout="no version here\n", stderr="")
    result = check_tool(make_spec())
    assert result.status == ToolStatus.UNKNOWN


@pytest.mark.parametrize(
    "installed,minimum,expected_ok",
    [
        ("2.10", "2.9", True),      # numeric compare, not lexicographic (2.10 > 2.9)
        ("2.9", "2.10", False),
        ("2.5", "2.5.0", True),     # unequal segment counts, equivalent
        ("2.5.1", "2.5", True),
        ("2.5-rc1", "2.5", True),   # pre-release suffix stripped for comparison
        ("2.4-rc1", "2.5", False),
        ("notaversion", "2.0", False),
    ],
)
def test_compare_versions(installed, minimum, expected_ok):
    ok, _note = _compare_versions(installed, minimum)
    assert ok == expected_ok


def test_compare_versions_unverified_minimum_passes_but_notes_it():
    ok, note = _compare_versions("1.0", "TODO_VERIFY")
    assert ok is True
    assert "not yet verified" in note
