from unittest.mock import patch, call

from src.services.app_launcher_service import AppLauncherService


def test_vscode_check_calls_shutil_which_code():
    service = AppLauncherService()
    with patch("src.services.app_launcher_service.shutil.which", return_value=None) as mock_which:
        service.check_vscode_available()
        mock_which.assert_called_once_with("code")


def test_cursor_check_calls_shutil_which_cursor():
    service = AppLauncherService()
    with patch("src.services.app_launcher_service.shutil.which", return_value=None) as mock_which:
        service.check_cursor_available()
        mock_which.assert_called_once_with("cursor")


def test_vscode_accepts_any_which_result():
    service = AppLauncherService()
    with patch("src.services.app_launcher_service.shutil.which",
               return_value="/usr/local/bin/code"):
        assert service.check_vscode_available().is_available


def test_cursor_accepts_any_which_result():
    service = AppLauncherService()
    with patch("src.services.app_launcher_service.shutil.which",
               return_value="/usr/local/bin/cursor"):
        assert service.check_cursor_available().is_available


def test_vscode_open_calls_which_code():
    service = AppLauncherService()
    with patch("src.services.app_launcher_service.shutil.which", return_value="/usr/bin/code") as mock_which, \
         patch("src.services.app_launcher_service.subprocess.Popen"), \
         patch.object(service, "validate_local_path",
                      return_value=type("A", (), {"is_available": True, "warning_message": ""})()):
        service.open_in_vscode("/tmp/test")
        mock_which.assert_called_once_with("code")


def test_cursor_open_calls_which_cursor():
    service = AppLauncherService()
    with patch("src.services.app_launcher_service.shutil.which", return_value="/usr/bin/cursor") as mock_which, \
         patch("src.services.app_launcher_service.subprocess.Popen"), \
         patch.object(service, "validate_local_path",
                      return_value=type("A", (), {"is_available": True, "warning_message": ""})()):
        service.open_in_cursor("/tmp/test")
        mock_which.assert_called_once_with("cursor")


def test_no_extension_restriction_on_vscode():
    for path in ["/usr/bin/code", "code", "code.CMD", "code.cmd", "code.exe", "/snap/bin/code"]:
        service = AppLauncherService()
        with patch("src.services.app_launcher_service.shutil.which", return_value=path):
            assert service.check_vscode_available().is_available


def test_no_extension_restriction_on_cursor():
    for path in ["/usr/bin/cursor", "cursor", "cursor.CMD", "cursor.cmd", "cursor.exe"]:
        service = AppLauncherService()
        with patch("src.services.app_launcher_service.shutil.which", return_value=path):
            assert service.check_cursor_available().is_available
