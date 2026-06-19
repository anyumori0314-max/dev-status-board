import os
from unittest.mock import patch, MagicMock

from src.services.app_launcher_service import AppLauncherService


def _make_valid_path_mock():
    return MagicMock(is_available=True, warning_message="")


def _assert_safe_message(message: str):
    assert message
    lower = message.lower()
    assert "\\users\\" not in lower
    assert "\\program files\\" not in lower
    assert "appdata" not in lower
    assert "errno" not in lower.replace("エラー", "")
    for key in ("GITHUB_TOKEN", "PATH", "HOME", "USERPROFILE"):
        assert os.environ.get(key, "__MISSING__") not in message or os.environ.get(key, "__MISSING__") == "__MISSING__"


def test_cursor_oserror_safe_message():
    service = AppLauncherService()
    error = OSError(22, "Invalid argument", r"C:\Users\anyum\AppData\Local\Programs\cursor\cursor.exe")
    with patch.object(service, "validate_local_path", return_value=_make_valid_path_mock()), \
         patch("src.services.app_launcher_service.shutil.which", return_value=r"C:\cursor.exe"), \
         patch("src.services.app_launcher_service.subprocess.Popen", side_effect=error):
        result = service.open_in_cursor("C:/work")
    assert not result.is_available
    _assert_safe_message(result.warning_message)
    assert r"C:\Users\anyum" not in result.warning_message


def test_vscode_oserror_safe_message():
    service = AppLauncherService()
    error = OSError(2, "No such file", r"C:\Users\anyum\AppData\Local\Programs\Microsoft VS Code\bin\code.cmd")
    with patch.object(service, "validate_local_path", return_value=_make_valid_path_mock()), \
         patch("src.services.app_launcher_service.shutil.which", return_value=r"C:\code.exe"), \
         patch("src.services.app_launcher_service.subprocess.Popen", side_effect=error):
        result = service.open_in_vscode("C:/work")
    assert not result.is_available
    _assert_safe_message(result.warning_message)
    assert r"C:\Users\anyum" not in result.warning_message


def test_powershell_oserror_safe_message():
    service = AppLauncherService()
    error = OSError(13, "Permission denied", r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
    with patch.object(service, "validate_local_path", return_value=_make_valid_path_mock()), \
         patch.object(service, "_find_powershell", return_value="powershell.exe"), \
         patch("src.services.app_launcher_service.subprocess.Popen", side_effect=error):
        result = service.open_powershell("C:/work")
    assert not result.is_available
    _assert_safe_message(result.warning_message)
    assert "powershell.exe" not in result.warning_message


def test_cursor_filenotfounderror_safe_message():
    service = AppLauncherService()
    with patch.object(service, "validate_local_path", return_value=_make_valid_path_mock()), \
         patch("src.services.app_launcher_service.shutil.which", return_value="/usr/bin/cursor"), \
         patch("src.services.app_launcher_service.subprocess.Popen",
               side_effect=FileNotFoundError("[Errno 2] No such file: '/usr/bin/cursor'")):
        result = service.open_in_cursor("/work")
    assert not result.is_available
    _assert_safe_message(result.warning_message)


def test_vscode_filenotfounderror_safe_message():
    service = AppLauncherService()
    with patch.object(service, "validate_local_path", return_value=_make_valid_path_mock()), \
         patch("src.services.app_launcher_service.shutil.which", return_value="/usr/bin/code"), \
         patch("src.services.app_launcher_service.subprocess.Popen",
               side_effect=FileNotFoundError("[Errno 2] No such file: '/usr/bin/code'")):
        result = service.open_in_vscode("/work")
    assert not result.is_available
    _assert_safe_message(result.warning_message)
