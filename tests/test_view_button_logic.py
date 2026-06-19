from src.models.launch_action import LaunchAction
from src.views.launch_view import ButtonState, collect_disabled_reasons, compute_button_states


def _make_status(path_ok=True, cursor_ok=True, vscode_ok=True, powershell_ok=True,
                 path_msg="", cursor_msg="", vscode_msg="", powershell_msg=""):
    return {
        "path_valid": LaunchAction(is_available=path_ok, warning_message=path_msg),
        "cursor": LaunchAction(is_available=cursor_ok, warning_message=cursor_msg),
        "vscode": LaunchAction(is_available=vscode_ok, warning_message=vscode_msg),
        "powershell": LaunchAction(
            is_available=powershell_ok,
            warning_message=powershell_msg,
        ),
    }


def test_vscode_enabled_when_available():
    buttons = compute_button_states(_make_status())
    assert not buttons["vscode"].disabled


def test_cursor_enabled_when_available():
    buttons = compute_button_states(_make_status())
    assert not buttons["cursor"].disabled


def test_vscode_disabled_when_cli_missing():
    buttons = compute_button_states(_make_status(vscode_ok=False, vscode_msg="codeコマンドが見つかりません"))
    assert buttons["vscode"].disabled


def test_cursor_disabled_when_cli_missing():
    buttons = compute_button_states(_make_status(cursor_ok=False, cursor_msg="cursorコマンドが見つかりません"))
    assert buttons["cursor"].disabled


def test_preferred_editor_does_not_disable_other():
    buttons = compute_button_states(_make_status())
    assert not buttons["cursor"].disabled
    assert not buttons["vscode"].disabled


def test_unavailable_button_has_reasons():
    buttons = compute_button_states(_make_status(
        vscode_ok=False, vscode_msg="codeコマンドが見つかりません"))
    assert len(buttons["vscode"].reasons) > 0
    assert "見つかりません" in buttons["vscode"].reasons[0]


def test_all_disabled_when_path_invalid():
    buttons = compute_button_states(_make_status(
        path_ok=False, path_msg="ローカルパスが設定されていません"))
    assert buttons["cursor"].disabled
    assert buttons["vscode"].disabled
    assert buttons["powershell"].disabled


def test_powershell_enabled_when_path_valid():
    buttons = compute_button_states(_make_status())
    assert not buttons["powershell"].disabled


def test_powershell_disabled_when_unavailable_with_valid_path():
    message = "PowerShellが見つかりません。PowerShellのインストールまたはPATHを確認してください。"
    buttons = compute_button_states(_make_status(
        powershell_ok=False,
        powershell_msg=message,
    ))
    assert buttons["powershell"].disabled
    assert buttons["powershell"].reasons == [message]


def test_powershell_disabled_when_local_path_is_missing():
    buttons = compute_button_states(_make_status(
        path_ok=False,
        path_msg="ローカルパスが設定されていません",
    ))
    assert buttons["powershell"].disabled


def test_powershell_disabled_when_local_path_does_not_exist():
    buttons = compute_button_states(_make_status(
        path_ok=False,
        path_msg="パスが存在しません",
    ))
    assert buttons["powershell"].disabled


def test_powershell_disabled_when_local_path_is_file():
    buttons = compute_button_states(_make_status(
        path_ok=False,
        path_msg="ディレクトリではありません",
    ))
    assert buttons["powershell"].disabled


def test_only_powershell_disabled_when_editors_are_available():
    buttons = compute_button_states(_make_status(
        cursor_ok=True,
        vscode_ok=True,
        powershell_ok=False,
        powershell_msg="PowerShellが見つかりません",
    ))
    assert not buttons["cursor"].disabled
    assert not buttons["vscode"].disabled
    assert buttons["powershell"].disabled


def test_collect_disabled_reasons_filters_empty():
    a1 = LaunchAction(warning_message="reason1")
    a2 = LaunchAction(warning_message="")
    a3 = LaunchAction(warning_message="reason2")
    assert collect_disabled_reasons(a1, a2, a3) == ["reason1", "reason2"]


def test_button_state_structure():
    buttons = compute_button_states(_make_status())
    for key in ("cursor", "vscode", "powershell"):
        assert isinstance(buttons[key], ButtonState)
        assert isinstance(buttons[key].disabled, bool)
        assert isinstance(buttons[key].reasons, list)
