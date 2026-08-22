import logging
from unittest.mock import patch, MagicMock

from esim_tool_manager.core.tool_manager import install_tool
from esim_tool_manager.core.tool_registry import ToolSpec
from esim_tool_manager.platform.linux_handler import LinuxAptHandler

TEST_LOGGER = logging.getLogger("test_install")


def make_spec(install_cmd=None):
    return ToolSpec(
        name="fakespice",
        description="test tool",
        check_cmd="fakespice -v",
        version_regex=r"fakespice-([0-9.]+)",
        min_version="1.0",
        install_cmd={"apt": "sudo apt install -y fakespice"} if install_cmd is None else install_cmd,
    )


@patch("esim_tool_manager.core.tool_manager._run_check_command")
def test_install_skipped_when_already_ok(mock_check):
    mock_check.return_value = (True, "fakespice-2.0")
    result = install_tool(make_spec(), LinuxAptHandler(), assume_yes=True, logger=TEST_LOGGER)
    assert result.succeeded is True
    assert result.attempted is False


@patch("esim_tool_manager.core.tool_manager._run_check_command")
def test_install_dry_run_never_calls_subprocess_run(mock_check):
    mock_check.return_value = (False, "")
    with patch("esim_tool_manager.core.tool_manager.subprocess.run") as mock_run:
        result = install_tool(
            make_spec(), LinuxAptHandler(), dry_run=True, assume_yes=True, logger=TEST_LOGGER
        )
        mock_run.assert_not_called()
    assert result.succeeded is True
    assert "Dry-run" in result.message


@patch("esim_tool_manager.core.tool_manager._run_check_command")
@patch("esim_tool_manager.core.tool_manager.subprocess.run")
def test_install_failure_when_command_exits_nonzero(mock_run, mock_check):
    mock_check.return_value = (False, "")
    mock_run.return_value = MagicMock(returncode=100, stdout="", stderr="Unable to locate package")
    result = install_tool(make_spec(), LinuxAptHandler(), assume_yes=True, logger=TEST_LOGGER)
    assert result.succeeded is False
    assert result.attempted is True


@patch("esim_tool_manager.core.tool_manager._run_check_command")
@patch("esim_tool_manager.core.tool_manager.subprocess.run")
def test_install_success_confirmed_by_post_check(mock_run, mock_check):
    mock_check.side_effect = [(False, ""), (True, "fakespice-1.5")]
    mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
    result = install_tool(make_spec(), LinuxAptHandler(), assume_yes=True, logger=TEST_LOGGER)
    assert result.succeeded is True
    assert result.attempted is True


def test_install_reports_missing_command_for_platform():
    spec = make_spec(install_cmd={})  # no 'apt' entry at all
    with patch("esim_tool_manager.core.tool_manager._run_check_command") as mock_check:
        mock_check.return_value = (False, "")
        result = install_tool(spec, LinuxAptHandler(), assume_yes=True, logger=TEST_LOGGER)
    assert result.succeeded is False
    assert result.attempted is False


def test_install_reports_no_handler():
    with patch("esim_tool_manager.core.tool_manager._run_check_command") as mock_check:
        mock_check.return_value = (False, "")
        result = install_tool(make_spec(), None, assume_yes=True, logger=TEST_LOGGER)
    assert result.succeeded is False
    assert result.attempted is False
