import json

from open_webui_tools.pc_control import Tools


def test_rejects_arbitrary_action():
    tools = Tools()
    result = json.loads(tools.pc_action("rm -rf /", ""))
    assert result["error"] == "invalid_action"


def test_system_status():
    tools = Tools()
    result = json.loads(tools.pc_action("system_status", ""))
    assert result["error"] is None
    assert "cpu_count" in result
    assert "memory" in result


def test_open_url_requires_explicit_permission():
    tools = Tools()
    tools.valves.desktop_enabled = False
    result = json.loads(tools.pc_action("open_url", "https://example.com"))
    assert result["error"] == "permission_required"


def test_open_url_rejects_credentials_and_unsupported_scheme():
    tools = Tools()
    tools.valves.desktop_enabled = True

    credential_url = json.loads(tools.pc_action(
        "open_url",
        "https://user:password@example.com",
    ))
    unsupported_url = json.loads(tools.pc_action("open_url", "file:///tmp"))

    assert credential_url["error"] == "invalid_input"
    assert unsupported_url["error"] == "invalid_input"


def test_open_directory_rejects_path_outside_allowed_root(tmp_path):
    tools = Tools()
    tools.valves.desktop_enabled = True
    tools.valves.allowed_directory_root = str(tmp_path)
    outside = tmp_path.parent

    result = json.loads(tools.pc_action("open_directory", str(outside)))
    assert result["error"] == "invalid_input"
