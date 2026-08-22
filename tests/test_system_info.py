from esim_tool_manager.core.system_info import detect_system


def test_detect_system_returns_populated_fields():
    info = detect_system()
    assert info.os_name  # e.g. "Linux"
    assert info.architecture
    assert info.python_version.count(".") >= 1


def test_pretty_output_contains_key_labels():
    info = detect_system()
    text = info.pretty()
    assert "OS:" in text
    assert "Python:" in text
