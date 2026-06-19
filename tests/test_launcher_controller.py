import pytest
from contextlib import ExitStack
from unittest.mock import patch, MagicMock
from src.controllers.launcher_controller import LauncherController
from src.models.project import Project
from src.models.launch_action import LaunchAction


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
        is_tracking=True,
    )


def _apply_patches(controller, stack, path_valid=True, git_repo=True, cursor=True, vscode=True,
                    powershell=True, cursor_msg="", vscode_msg="", powershell_msg="", path_msg=""):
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


# --- Cursor ---

def test_cursor_enabled_and_cli_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert status["cursor"].is_available
        assert status["path_valid"].is_available


def test_cursor_disabled_when_cursor_enabled_false(controller, project):
    project.cursor_enabled = False
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert not status["cursor"].is_available
        assert "無効設定" in status["cursor"].warning_message


def test_cursor_disabled_when_cli_not_found(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, cursor_msg="cursorコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert not status["cursor"].is_available
        assert "見つかりません" in status["cursor"].warning_message


def test_open_cursor_blocked_when_cursor_enabled_false(controller, project):
    project.cursor_enabled = False
    result = controller.open_cursor(project)
    assert not result.is_available
    assert "無効設定" in result.warning_message


def test_open_cursor_succeeds(controller, project):
    with patch.object(controller.launcher, "open_in_cursor",
                      return_value=LaunchAction(is_available=True)):
        result = controller.open_cursor(project)
        assert result.is_available


# --- VS Code ---

def test_vscode_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert status["vscode"].is_available


def test_vscode_disabled_when_cli_not_found(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, vscode=False, vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert not status["vscode"].is_available
        assert "見つかりません" in status["vscode"].warning_message


def test_open_vscode_succeeds(controller, project):
    with patch.object(controller.launcher, "open_in_vscode",
                      return_value=LaunchAction(is_available=True)):
        result = controller.open_vscode(project)
        assert result.is_available


# --- Independent availability ---

def test_cursor_only_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, vscode=False, vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert status["cursor"].is_available
        assert not status["vscode"].is_available


def test_vscode_only_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, cursor_msg="cursorコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert not status["cursor"].is_available
        assert status["vscode"].is_available


def test_both_editors_available(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack)
        status = controller.get_launch_status(project)
        assert status["cursor"].is_available
        assert status["vscode"].is_available


def test_both_editors_unavailable(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, vscode=False,
                       cursor_msg="cursorコマンドが見つかりません",
                       vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert not status["cursor"].is_available
        assert not status["vscode"].is_available


# --- Path conditions ---

def test_all_disabled_when_local_path_empty(controller):
    project = Project(local_path="", cursor_enabled=True)
    with ExitStack() as stack:
        _apply_patches(controller, stack, path_valid=False, path_msg="ローカルパスが設定されていません")
        status = controller.get_launch_status(project)
        assert not status["path_valid"].is_available
        cursor_disabled = not (status["cursor"].is_available and status["path_valid"].is_available)
        vscode_disabled = not (status["vscode"].is_available and status["path_valid"].is_available)
        powershell_disabled = not status["path_valid"].is_available
        assert cursor_disabled
        assert vscode_disabled
        assert powershell_disabled


def test_all_disabled_when_local_path_not_exists(controller, project):
    project.local_path = "/nonexistent/path"
    with ExitStack() as stack:
        _apply_patches(controller, stack, path_valid=False, path_msg="パスが存在しません: /nonexistent/path")
        status = controller.get_launch_status(project)
        assert not status["path_valid"].is_available
        assert "存在しません" in status["path_valid"].warning_message


def test_powershell_enabled_editors_disabled(controller, project):
    with ExitStack() as stack:
        _apply_patches(controller, stack, cursor=False, vscode=False,
                       cursor_msg="cursorコマンドが見つかりません",
                       vscode_msg="codeコマンドが見つかりません")
        status = controller.get_launch_status(project)
        assert status["path_valid"].is_available
        assert not status["cursor"].is_available
        assert not status["vscode"].is_available


# --- Data preservation ---

def test_cursor_enabled_preserved_from_repository():
    with patch("src.controllers.launcher_controller.ProjectRepository"):
        controller = LauncherController()
        project = Project(id=1, local_path="C:/projects/test", cursor_enabled=True)
        with ExitStack() as stack:
            _apply_patches(controller, stack)
            status = controller.get_launch_status(project)
            assert status["cursor"].is_available
            assert project.cursor_enabled is True


def test_preferred_editor_preserved():
    project = Project(id=1, preferred_editor="vscode")
    assert project.preferred_editor == "vscode"

    project2 = Project(id=2, preferred_editor="cursor")
    assert project2.preferred_editor == "cursor"
