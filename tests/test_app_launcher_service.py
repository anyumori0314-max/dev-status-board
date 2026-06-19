import pytest
from unittest.mock import patch, MagicMock
from src.services.app_launcher_service import AppLauncherService


@pytest.fixture
def service():
    return AppLauncherService()


def test_validate_empty_path(service):
    action = service.validate_local_path("")
    assert not action.is_available
    assert "設定されていません" in action.warning_message


def test_validate_nonexistent_path(service):
    action = service.validate_local_path("/nonexistent/path/xyz")
    assert not action.is_available
    assert "存在しません" in action.warning_message


@patch("src.services.app_launcher_service.Path")
def test_validate_valid_path(mock_path_cls, service):
    mock_path = MagicMock()
    mock_path.exists.return_value = True
    mock_path.is_dir.return_value = True
    mock_path_cls.return_value = mock_path

    action = service.validate_local_path("/valid/path")
    assert action.is_available


@patch("src.services.app_launcher_service.Path")
def test_validate_rejects_file_path(mock_path_cls, service):
    mock_path_cls.return_value = MagicMock(exists=lambda: True, is_dir=lambda: False)
    assert not service.validate_local_path("C:/file.txt").is_available


# --- Cursor CLI ---

@patch("src.services.app_launcher_service.shutil.which", return_value=None)
def test_check_cursor_not_found(mock_which, service):
    action = service.check_cursor_available()
    assert not action.is_available
    assert "見つかりません" in action.warning_message


@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Users\anyum\AppData\Local\Programs\cursor\resources\app\bin\cursor.CMD")
def test_check_cursor_available_with_cmd(mock_which, service):
    action = service.check_cursor_available()
    assert action.is_available


@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Program Files\cursor\cursor.exe")
def test_check_cursor_available_with_exe(mock_which, service):
    action = service.check_cursor_available()
    assert action.is_available


# --- VS Code CLI ---

@patch("src.services.app_launcher_service.shutil.which", return_value=None)
def test_check_vscode_not_found(mock_which, service):
    action = service.check_vscode_available()
    assert not action.is_available
    assert "codeコマンドが見つかりません" in action.warning_message


@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Users\anyum\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd")
def test_check_vscode_available_with_cmd(mock_which, service):
    action = service.check_vscode_available()
    assert action.is_available


@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Program Files\Microsoft VS Code\bin\code.exe")
def test_check_vscode_available_with_exe(mock_which, service):
    action = service.check_vscode_available()
    assert action.is_available


# --- Git repo ---

@patch("src.services.app_launcher_service.subprocess.run")
def test_check_git_repo_not_git(mock_run, service):
    mock_run.return_value = MagicMock(returncode=1, stdout="")

    with patch.object(service, "validate_local_path") as mock_validate:
        mock_validate.return_value = MagicMock(is_available=True, warning_message="")
        action = service.check_git_repo("/some/path")
        assert not action.is_available


# --- Browser ---

@patch("src.services.app_launcher_service.webbrowser.open")
def test_open_in_browser(mock_open, service):
    action = service.open_in_browser("https://github.com/test/repo")
    assert action.is_available
    mock_open.assert_called_once_with("https://github.com/test/repo")


def test_open_in_browser_empty_url(service):
    action = service.open_in_browser("")
    assert not action.is_available
    assert "URL" in action.warning_message


@pytest.mark.parametrize("url", [
    "http://github.com/a/b", "file:///tmp/x", "javascript:alert(1)",
    "https://example.com/a", "https://user:pass@github.com/a", "https://github.com/a\nhttps://evil.test", "",
])
def test_rejects_unsafe_github_urls(service, url):
    assert not service.validate_github_url(url)[0]


# --- Cursor launch ---

@patch("src.services.app_launcher_service.subprocess.Popen")
@patch("src.services.app_launcher_service.shutil.which", return_value=None)
def test_open_cursor_no_cursor(mock_which, mock_popen, service):
    with patch.object(service, "validate_local_path") as mock_validate:
        mock_validate.return_value = MagicMock(is_available=True, warning_message="")
        action = service.open_in_cursor("/some/path")
        assert not action.is_available
        mock_popen.assert_not_called()


@patch("src.services.app_launcher_service.subprocess.Popen")
@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Users\anyum\AppData\Local\Programs\cursor\resources\app\bin\cursor.CMD")
def test_cursor_launch_uses_full_path(mock_which, mock_popen, service):
    with patch.object(service, "validate_local_path", return_value=MagicMock(is_available=True, warning_message="")):
        result = service.open_in_cursor("C:/work")
    assert result.is_available
    args = mock_popen.call_args
    assert args[0][0][0] == r"C:\Users\anyum\AppData\Local\Programs\cursor\resources\app\bin\cursor.CMD"
    assert args[0][0][1] == "C:/work"


@patch("src.services.app_launcher_service.subprocess.Popen")
@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Programs\cursor\cursor.exe")
def test_cursor_launch_no_shell_true(mock_which, mock_popen, service):
    with patch.object(service, "validate_local_path", return_value=MagicMock(is_available=True, warning_message="")):
        service.open_in_cursor("C:/work")
    call_kwargs = mock_popen.call_args[1]
    assert "shell" not in call_kwargs or call_kwargs["shell"] is not True


# --- VS Code launch ---

@patch("src.services.app_launcher_service.subprocess.Popen")
@patch("src.services.app_launcher_service.shutil.which", return_value=None)
def test_open_vscode_no_code(mock_which, mock_popen, service):
    with patch.object(service, "validate_local_path") as mock_validate:
        mock_validate.return_value = MagicMock(is_available=True, warning_message="")
        action = service.open_in_vscode("/some/path")
        assert not action.is_available
        assert "codeコマンドが見つかりません" in action.warning_message
        mock_popen.assert_not_called()


@patch("src.services.app_launcher_service.subprocess.Popen")
@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Users\anyum\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd")
def test_vscode_launch_uses_full_path(mock_which, mock_popen, service):
    with patch.object(service, "validate_local_path", return_value=MagicMock(is_available=True, warning_message="")):
        result = service.open_in_vscode("C:/work")
    assert result.is_available
    args = mock_popen.call_args
    assert args[0][0][0] == r"C:\Users\anyum\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd"
    assert args[0][0][1] == "C:/work"


@patch("src.services.app_launcher_service.subprocess.Popen")
@patch("src.services.app_launcher_service.shutil.which",
       return_value=r"C:\Program Files\Microsoft VS Code\bin\code.exe")
def test_vscode_launch_no_shell_true(mock_which, mock_popen, service):
    with patch.object(service, "validate_local_path", return_value=MagicMock(is_available=True, warning_message="")):
        service.open_in_vscode("C:/work")
    call_kwargs = mock_popen.call_args[1]
    assert "shell" not in call_kwargs or call_kwargs["shell"] is not True


def test_open_vscode_empty_path(service):
    action = service.open_in_vscode("")
    assert not action.is_available
    assert "設定されていません" in action.warning_message


def test_open_vscode_nonexistent_path(service):
    action = service.open_in_vscode("/nonexistent/path/xyz")
    assert not action.is_available
    assert "存在しません" in action.warning_message


@patch("src.services.app_launcher_service.Path")
def test_open_vscode_rejects_file_path(mock_path_cls, service):
    mock_path_cls.return_value = MagicMock(exists=lambda: True, is_dir=lambda: False)
    action = service.open_in_vscode("C:/file.txt")
    assert not action.is_available
    assert "ディレクトリではありません" in action.warning_message


# --- PowerShell ---

@patch.object(AppLauncherService, "_find_powershell", return_value="")
def test_check_powershell_not_found(mock_find, service):
    action = service.check_powershell_available()
    assert not action.is_available
    assert "インストールまたはPATH" in action.warning_message


@patch.object(AppLauncherService, "_find_powershell", return_value="pwsh.exe")
def test_check_powershell_available(mock_find, service):
    assert service.check_powershell_available().is_available

@patch("src.services.app_launcher_service.subprocess.Popen")
def test_open_powershell_no_path(mock_popen, service):
    action = service.open_powershell("")
    assert not action.is_available
    mock_popen.assert_not_called()


@patch("src.services.app_launcher_service.subprocess.Popen")
def test_powershell_path_is_cwd_not_command(mock_popen, service):
    dangerous = "C:/作業/it's; & | folder"
    with patch.object(service, "validate_local_path", return_value=MagicMock(is_available=True, warning_message="")), \
         patch.object(service, "_find_powershell", return_value="pwsh.exe"):
        action = service.open_powershell(dangerous)
    assert action.is_available
    mock_popen.assert_called_once_with(["pwsh.exe", "-NoExit"], cwd=dangerous)
    command, = mock_popen.call_args.args
    assert isinstance(command, list)
    assert "-Command" not in command
    assert mock_popen.call_args.kwargs.get("shell") is not True


@patch("src.services.app_launcher_service.subprocess.Popen")
def test_powershell_executable_missing(mock_popen, service):
    with patch.object(service, "validate_local_path", return_value=MagicMock(is_available=True, warning_message="")), \
         patch.object(service, "_find_powershell", return_value=""):
        assert not service.open_powershell("C:/work").is_available
    mock_popen.assert_not_called()
