from src.models.local_git_snapshot import LocalGitSnapshot
from src.models.project import Project
from src.models.repo_snapshot import RepoSnapshot


class NextActionService:
    """Pure recommendation logic; environment discovery belongs to launch services."""

    def suggest(self, project: Project, git_work_state: str,
                repo_snapshot: RepoSnapshot | None = None,
                local_snapshot: LocalGitSnapshot | None = None,
                branches: list | None = None,
                cursor_available: bool | None = None) -> str:
        messages = {
            "actions_failed": "GitHub Actionsの失敗原因を確認してください",
            "uncommitted_changes": "未commitの変更内容を確認してください",
            "unpushed_commits": "未pushコミットを確認してください",
            "under_review": "open中のPull Requestをレビューしてください",
            "pr_required": "作業ブランチのPull Requestを確認してください",
            "open_pr": "open中のPull Requestをレビューしてください",
            "feature_branch": "featureブランチのPull Requestを作成してください",
        }
        if git_work_state in messages:
            return messages[git_work_state]
        if not project.local_path:
            return "ローカルパスを登録してください"
        if local_snapshot and local_snapshot.path_exists and not local_snapshot.is_git_repo:
            return "ローカルパスがGitリポジトリか確認してください"
        if repo_snapshot:
            if not repo_snapshot.has_readme:
                return "README.mdを作成してください"
            if not repo_snapshot.has_mvp_md:
                return "docs/MVP.mdを作成してください"
            if not repo_snapshot.has_mvc_md:
                return "docs/MVC.mdを作成してください"
        if cursor_available is False:
            return "CursorのインストールまたはPATHを確認してください"
        if git_work_state in ("mvc_designed", "mvp_spec", "readme_exists") and not any(
            (b if isinstance(b, str) else b.get("name", "")).startswith("feature/") for b in (branches or [])
        ):
            return "feature/ブランチを作成してください"
        return "次の開発タスクを確認してください"
