import pytest
from contextlib import ExitStack
from unittest.mock import patch

from src.controllers.launcher_controller import LauncherController
from src.models.launch_action import LaunchAction
from src.models.project import Project


@pytest.fixture
def controller():
    with patch("src.controllers.launcher_controller.ProjectRepository"):
        return LauncherController()


@pytest.fixture
def project():
    return Project(
        id=1,
        github_owner="test",
        github_repo="repo",
        repo_url="https://github.com/test/repo",
        local_path="C:/projects/test",
        cursor_enabled=True,
        preferred_editor="cursor",
    )


def _apply_patches(controller, stack, path_valid=True, git_repo=True,
                   cursor=True, vscode=True, powershell=True,
                   cursor_msg="", vscode_msg="", powershell_msg="", path_msg=""):
    if not powershell and not powershell_msg:
        powershell_msg = "PowerShellが見つかりません。PowerShellのインストールまたはPATHを確認してください。"
    stack.enter_context(patch.object(
        controller.launcher, "validate_local_path",
        return_value=LaunchAction(is_available=path_valid, warning_message=path_msg)))
    stack.enter_context(patch.object(
        controller.launcher, "check_git_repo",
        return_value=LaunchAction(is_available=git_repo)))
    stack.enter_context(patch.object(
        controller.launcher, "check_cursor_available",
        return_value=LaunchAction(is_available=cursor, warning_message=cursor_msg)))
    stack.enter_context(patch.object(
        controller.launcher, "check_vscode_available",
        return_value=LaunchAction(is_available=vscode, warning_message=vscode_msg)))
    stack.enter_context(patch.object(
        controller.launcher, "check_powershell_available",
        return_value=LaunchAction(
            is_available=powershell,
            warning_message=powershell_msg,
        )))


def test_status_contains_all_required_keys(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert "cursor" in status
        assert "vscode" in status
        assert "powershell" in status
        assert "preferred_editor" in status
        assert "local_path" in status
        assert "path_valid" in status


def test_cursor_only_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, vscode=False, vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert status["cursor"].is_available
        assert not status["vscode"].is_available
        assert status["powershell"].is_available


def test_vscode_only_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, cursor_msg="cursorコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert not status["cursor"].is_available
        assert status["vscode"].is_available


def test_both_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert status["cursor"].is_available
        assert status["vscode"].is_available
        assert status["powershell"].is_available


def test_both_unavailable(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, vscode=False,
                       cursor_msg="cursorコマンドが見つかりません",
                       vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert not status["cursor"].is_available
        assert not status["vscode"].is_available
        assert "見つかりません" in status["cursor"].warning_message
        assert "見つかりません" in status["vscode"].warning_message


def test_no_local_path(controller):
    project = Project(local_path="", cursor_enabled=True, preferred_editor="cursor")
    with ExitStack() as stack:
        _apply_patches(controller, stack, path_valid=False, path_msg="ローカルパスが設定されていません")
        status = controller.get_launch_status(project)
        assert not status["path_valid"].is_available
        assert status["local_path"] == ""


def test_nonexistent_local_path(controller, project):
    project.local_path = "/nonexistent/path"
    with ExitStack() as stack:
        _apply_patches(controller, stack, path_valid=False, path_msg="パスが存在しません")
        status = controller.get_launch_status(project)
        assert not status["path_valid"].is_available
        assert "存在しません" in status["path_valid"].warning_message


def test_local_path_is_file(controller, project):
    project.local_path = "C:/file.txt"
    with ExitStack() as stack:
        _apply_patches(controller, stack, path_valid=False, path_msg="ディレクトリではありません")
        status = controller.get_launch_status(project)
        assert not status["path_valid"].is_available


def test_preferred_editor_passed_through(controller, project):
    project.preferred_editor = "vscode"
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert status["preferred_editor"] == "vscode"


def test_local_path_passed_through(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert status["local_path"] == "C:/projects/test"


def test_powershell_unavailable(controller, project):
    with ExitStack() as stack:
        _apply_patches(
            controller,
            stack,
            powershell=False,
            powershell_msg="PowerShellが見つかりません。PowerShellのインストールまたはPATHを確認してください。",
        )
        status = controller.get_launch_status(project)
        assert not status["powershell"].is_available
        assert "見つかりません" in status["powershell"].warning_message


def test_powershell_unavailable_reason_reaches_view(controller, project):
    message = "PowerShellが見つかりません。PowerShellのインストールまたはPATHを確認してください。"
    with ExitStack() as stack:
        _apply_patches(
            controller,
            stack,
            powershell=False,
            powershell_msg=message,
        )
        status = controller.get_launch_status(project)

    from src.views.launch_view import compute_button_states

    powershell_button = compute_button_states(status)["powershell"]
    assert powershell_button.disabled
    assert powershell_button.reasons == [message]


def test_disabled_reasons_for_each_tool(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, vscode=False, powershell=False,
                       cursor_msg="cursorコマンドが見つかりません",
                       vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert status["cursor"].warning_message
        assert status["vscode"].warning_message
        assert status["powershell"].warning_message


def test_view_key_names_match_controller(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        from src.views.launch_view import compute_button_states
        buttons = compute_button_states(status)
        assert "cursor" in buttons
        assert "vscode" in buttons
        assert "powershell" in buttons
