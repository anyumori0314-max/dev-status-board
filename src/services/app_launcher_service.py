import logging
import shutil
import subprocess
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

from src.models.launch_action import LaunchAction

logger = logging.getLogger(__name__)


class AppLauncherService:
    def validate_local_path(self, local_path: str) -> LaunchAction:
        action = LaunchAction(action_type="validate", target_path=local_path)

        if not local_path:
            action.warning_message = "ローカルパスが設定されていません"
            return action

        path = Path(local_path)
        if not path.exists():
            action.warning_message = f"パスが存在しません: {local_path}"
            return action

        if not path.is_dir():
            action.warning_message = f"ディレクトリではありません: {local_path}"
            return action

        action.is_available = True
        return action

    def check_git_repo(self, local_path: str) -> LaunchAction:
        action = LaunchAction(action_type="git_check", target_path=local_path)

        validation = self.validate_local_path(local_path)
        if not validation.is_available:
            action.warning_message = validation.warning_message
            return action

        try:
            result = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                cwd=local_path,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0 and result.stdout.strip() == "true":
                action.is_available = True
            else:
                action.warning_message = "Gitリポジトリではありません"
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
            action.warning_message = "Git状態の確認に失敗しました"

        return action

    def check_cursor_available(self) -> LaunchAction:
        action = LaunchAction(action_type="cursor_check")
        cursor_path = shutil.which("cursor")
        if cursor_path:
            action.is_available = True
        else:
            action.warning_message = "cursorコマンドが見つかりません。PATHを確認してください"
        return action

    def check_vscode_available(self) -> LaunchAction:
        action = LaunchAction(action_type="vscode_check")
        vscode_path = shutil.which("code")
        if vscode_path:
            action.is_available = True
        else:
            action.warning_message = "VS Codeのcodeコマンドが見つかりません。PATHを確認してください"
        return action

    def check_powershell_available(self) -> LaunchAction:
        action = LaunchAction(action_type="powershell_check")
        if self._find_powershell():
            action.is_available = True
        else:
            action.warning_message = (
                "PowerShellが見つかりません。"
                "PowerShellのインストールまたはPATHを確認してください。"
            )
        return action

    def open_in_cursor(self, local_path: str) -> LaunchAction:
        action = LaunchAction(action_type="cursor_open", target_path=local_path)

        validation = self.validate_local_path(local_path)
        if not validation.is_available:
            action.warning_message = validation.warning_message
            return action

        cursor_path = shutil.which("cursor")
        if not cursor_path:
            action.warning_message = "cursorコマンドが見つかりません。PATHを確認してください"
            return action

        try:
            subprocess.Popen(
                [cursor_path, local_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            action.is_available = True
        except (FileNotFoundError, OSError) as e:
            logger.debug("Cursor launch failed: %s", e)
            action.warning_message = "Cursorの起動に失敗しました。cursorコマンドとローカルパスを確認してください"

        return action

    def open_in_vscode(self, local_path: str) -> LaunchAction:
        action = LaunchAction(action_type="vscode_open", target_path=local_path)

        validation = self.validate_local_path(local_path)
        if not validation.is_available:
            action.warning_message = validation.warning_message
            return action

        vscode_path = shutil.which("code")
        if not vscode_path:
            action.warning_message = "VS Codeのcodeコマンドが見つかりません。PATHを確認してください"
            return action

        try:
            subprocess.Popen(
                [vscode_path, local_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            action.is_available = True
        except (FileNotFoundError, OSError) as e:
            logger.debug("VS Code launch failed: %s", e)
            action.warning_message = "VS Codeの起動に失敗しました。codeコマンドとローカルパスを確認してください"

        return action

    def validate_github_url(self, url: str) -> tuple[bool, str]:
        if not url:
            return False, "URLが指定されていません"

        if any(c in url for c in ("\n", "\r", "\x00")):
            return False, "URLに不正な文字が含まれています"

        try:
            parsed = urlparse(url)
        except ValueError:
            return False, "URLの形式が不正です"

        if parsed.scheme != "https":
            return False, "httpsスキームのURLのみ許可されています"

        hostname = (parsed.hostname or "").lower()
        if hostname not in ("github.com", "www.github.com"):
            return False, "github.comドメインのURLのみ許可されています"

        if parsed.username or parsed.password:
            return False, "認証情報を含むURLは許可されていません"

        return True, ""

    def open_in_browser(self, url: str) -> LaunchAction:
        action = LaunchAction(action_type="browser_open", target_url=url)

        valid, error_msg = self.validate_github_url(url)
        if not valid:
            action.warning_message = error_msg
            return action

        try:
            webbrowser.open(url)
            action.is_available = True
        except Exception as e:
            logger.debug("Browser launch failed: %s", e)
            action.warning_message = "ブラウザの起動に失敗しました"
        return action

    def open_powershell(self, local_path: str) -> LaunchAction:
        action = LaunchAction(action_type="powershell_open", target_path=local_path)

        validation = self.validate_local_path(local_path)
        if not validation.is_available:
            action.warning_message = validation.warning_message
            return action

        ps_exe = self._find_powershell()
        if not ps_exe:
            action.warning_message = (
                "PowerShellが見つかりません。"
                "PowerShellのインストールまたはPATHを確認してください。"
            )
            return action

        try:
            subprocess.Popen(
                [ps_exe, "-NoExit"],
                cwd=local_path,
            )
            action.is_available = True
        except (FileNotFoundError, OSError) as e:
            logger.debug("PowerShell launch failed: %s", e)
            action.warning_message = "PowerShellの起動に失敗しました。PowerShellとローカルパスを確認してください"

        return action

    def _find_powershell(self) -> str:
        for name in ("pwsh", "powershell"):
            if shutil.which(name):
                return name
        return ""
