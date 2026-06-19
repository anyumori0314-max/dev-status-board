import subprocess
from pathlib import Path

from src.config.settings import ALLOWED_GIT_COMMANDS
from src.models.local_git_snapshot import LocalGitSnapshot


class GitCommandNotAllowedError(Exception):
    pass


class GitLocalService:
    def get_snapshot(self, project_id: int, local_path: str) -> LocalGitSnapshot:
        snap = LocalGitSnapshot(project_id=project_id)

        if not local_path:
            return snap

        path = Path(local_path)
        snap.path_exists = path.exists()
        if not snap.path_exists:
            return snap

        snap.is_git_repo = self._is_git_repo(local_path)
        if not snap.is_git_repo:
            return snap

        snap.current_branch = self._get_current_branch(local_path)
        porcelain = self._get_status_porcelain(local_path)
        snap.has_uncommitted_changes = len(porcelain) > 0
        snap.uncommitted_details = porcelain

        unpushed, unpulled = self._get_push_pull_counts(local_path)
        snap.unpushed_count = unpushed
        snap.unpulled_count = unpulled

        commit_info = self._get_latest_commit(local_path)
        snap.latest_commit_hash = commit_info.get("hash", "")
        snap.latest_commit_message = commit_info.get("message", "")
        snap.latest_commit_author = commit_info.get("author", "")
        snap.latest_commit_date = commit_info.get("date", "")

        return snap

    def _validate_command(self, args: list[str]) -> None:
        if not args or args[0] != "git":
            raise GitCommandNotAllowedError(f"許可されていないコマンド: {args}")

        for allowed in ALLOWED_GIT_COMMANDS:
            if args == allowed:
                return
            if allowed[:2] == ["git", "rev-list"] and args[:len(allowed)] == allowed and len(args) == len(allowed) + 1:
                return

        raise GitCommandNotAllowedError(
            f"許可されていないGitコマンド: {' '.join(args)}"
        )

    def _run_git(self, args: list[str], cwd: str) -> tuple[str, bool]:
        self._validate_command(args)
        try:
            result = subprocess.run(
                args,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.stdout.strip(), result.returncode == 0
        except GitCommandNotAllowedError:
            raise
        except Exception:
            return "", False

    def _is_git_repo(self, path: str) -> bool:
        output, ok = self._run_git(
            ["git", "rev-parse", "--is-inside-work-tree"], path
        )
        return ok and output == "true"

    def _get_current_branch(self, path: str) -> str:
        output, ok = self._run_git(
            ["git", "branch", "--show-current"], path
        )
        return output if ok else ""

    def _get_status_porcelain(self, path: str) -> str:
        output, ok = self._run_git(
            ["git", "status", "--porcelain"], path
        )
        return output if ok else ""

    def _get_push_pull_counts(self, path: str) -> tuple[int, int]:
        output, ok = self._run_git(
            ["git", "rev-list", "--left-right", "--count", "@{u}...HEAD"], path
        )
        if not ok or not output:
            return 0, 0
        parts = output.split()
        if len(parts) == 2:
            try:
                return int(parts[1]), int(parts[0])
            except ValueError:
                return 0, 0
        return 0, 0

    def _get_latest_commit(self, path: str) -> dict:
        output, ok = self._run_git(
            ["git", "log", "-1", "--pretty=format:%H%n%s%n%an%n%ai"], path
        )
        if not ok or not output:
            return {}
        lines = output.split("\n")
        if len(lines) >= 4:
            return {
                "hash": lines[0],
                "message": lines[1],
                "author": lines[2],
                "date": lines[3],
            }
        return {}
