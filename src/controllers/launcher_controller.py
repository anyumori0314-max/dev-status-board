from src.models.project import Project
from src.models.launch_action import LaunchAction
from src.services.app_launcher_service import AppLauncherService
from src.repositories.project_repository import ProjectRepository
from datetime import datetime


class LauncherController:
    def __init__(self):
        self.launcher = AppLauncherService()
        self.project_repo = ProjectRepository()

    def get_launch_status(self, project: Project) -> dict:
        path_valid = self.launcher.validate_local_path(project.local_path)
        git_repo = self.launcher.check_git_repo(project.local_path)

        if not project.cursor_enabled:
            cursor = LaunchAction(
                action_type="cursor_check",
                warning_message="Cursor起動が無効設定です",
            )
        else:
            cursor = self.launcher.check_cursor_available()

        vscode = self.launcher.check_vscode_available()

        powershell = self.launcher.check_powershell_available()

        return {
            "path_valid": path_valid,
            "git_repo": git_repo,
            "cursor": cursor,
            "vscode": vscode,
            "powershell": powershell,
            "preferred_editor": project.preferred_editor,
            "local_path": project.local_path,
        }

    def open_cursor(self, project: Project) -> LaunchAction:
        if not project.cursor_enabled:
            return LaunchAction(
                action_type="cursor_open",
                warning_message="Cursor起動が無効設定です",
            )
        result = self.launcher.open_in_cursor(project.local_path)
        if result.is_available:
            project.last_opened_at = datetime.now().isoformat()
            self.project_repo.update(project)
        return result

    def open_vscode(self, project: Project) -> LaunchAction:
        result = self.launcher.open_in_vscode(project.local_path)
        if result.is_available:
            project.last_opened_at = datetime.now().isoformat()
            self.project_repo.update(project)
        return result

    def open_github(self, project: Project) -> LaunchAction:
        return self.launcher.open_in_browser(project.repo_url)

    def open_powershell(self, project: Project) -> LaunchAction:
        return self.launcher.open_powershell(project.local_path)
