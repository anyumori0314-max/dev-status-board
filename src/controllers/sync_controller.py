from dataclasses import replace

from src.config.settings import BRANCH_CATEGORIES, BRANCH_PREFIX_CATEGORIES, DOC_CHECK_PATHS
from src.models.branch_snapshot import BranchSnapshot
from src.models.project import Project
from src.models.repo_snapshot import RepoSnapshot
from src.repositories.snapshot_repository import SnapshotRepository
from src.services.git_local_service import GitLocalService
from src.services.github_client import GitHubClient
from src.services.next_action_service import NextActionService


class SyncController:
    def __init__(self, github=None, git_local=None, snapshot_repo=None):
        self.github = github or GitHubClient()
        self.git_local = git_local or GitLocalService()
        self.snapshot_repo = snapshot_repo or SnapshotRepository()
        self.next_action = NextActionService()

    def sync_project(self, project: Project) -> dict:
        previous = self.snapshot_repo.get_latest_repo_snapshot(project.id)
        snap = replace(previous, id=None) if previous else RepoSnapshot(project_id=project.id, default_branch=project.default_branch)
        snap.project_id = project.id
        snap.phase = project.project_phase
        updated: list[str] = []
        failed: list[str] = []
        prs: list[dict] | None = None
        branches_data: list[dict] | None = None

        def fetch(name, callback):
            try:
                value = callback()
                updated.append(name)
                return value
            except Exception as exc:
                failed.append(f"{name}: 取得に失敗しました")
                return None

        prs = fetch("pull_requests", lambda: self.github.get_pull_requests(project.github_owner, project.github_repo, "all"))
        if prs is not None:
            snap.open_pr_count = sum(p.get("state") == "open" for p in prs)

        issues = fetch("issues", lambda: self.github.get_open_issues(project.github_owner, project.github_repo))
        if issues is not None:
            snap.open_issue_count = len(issues)

        runs = fetch("actions", lambda: self.github.get_workflow_runs(project.github_owner, project.github_repo))
        if runs is not None:
            latest = runs[0] if runs else {}
            snap.latest_action_status = latest.get("status", "")
            snap.latest_action_conclusion = latest.get("conclusion") or ""
            snap.latest_action_name = latest.get("name", "")
            snap.latest_action_url = latest.get("html_url", "")
            snap.latest_action_branch = latest.get("head_branch", "")
            snap.latest_action_run_at = latest.get("created_at", "")

        doc_attrs = {"README.md": "has_readme", "docs/MVP.md": "has_mvp_md", "docs/MVC.md": "has_mvc_md", "docs/BEST_PRACTICES.md": "has_best_practices_md"}
        for path in DOC_CHECK_PATHS:
            exists = fetch(f"document:{path}", lambda path=path: self.github.file_exists(project.github_owner, project.github_repo, path))
            if exists is not None:
                setattr(snap, doc_attrs[path], exists)

        branches_data = fetch("branches", lambda: self.github.get_branches(project.github_owner, project.github_repo))
        branch_snapshots: list[BranchSnapshot] = []
        if branches_data is not None:
            open_prs = prs if prs is not None else []
            previous_branches = {
                branch.branch_name: branch
                for branch in self.snapshot_repo.get_branch_snapshots(project.id)
            } if prs is None else {}
            for branch in branches_data:
                name = branch.get("name", "")
                branch_snapshots.append(BranchSnapshot(
                    project_id=project.id, branch_name=name,
                    is_default=name == project.default_branch,
                    is_protected=bool(branch.get("protected")),
                    latest_commit_sha=branch.get("commit", {}).get("sha", "")[:8],
                    has_open_pr=(previous_branches[name].has_open_pr if name in previous_branches else
                                 any(p.get("state") == "open" and p.get("head", {}).get("ref") == name for p in open_prs)),
                    category=self._classify_branch(name),
                    recommended_action=self._recommend_branch_action(name),
                ))
            self.snapshot_repo.replace_branch_snapshots(project.id, branch_snapshots)

        local = None
        if project.local_path:
            local = self.git_local.get_snapshot(project.id, project.local_path)
            self.snapshot_repo.save_local_git_snapshot(local)

        snap.git_work_state = self._git_work_state(snap, local, prs, branches_data, project.default_branch)
        snap.next_action = self.next_action.suggest(project, snap.git_work_state, snap, local, branches_data or [])

        if updated:
            self.snapshot_repo.save_repo_snapshot(snap)
        status = "success" if not failed else ("partial_success" if updated else "failure")
        return {
            "status": status, "repo_snapshot": snap if updated else previous,
            "branches": branch_snapshots if branches_data is not None else self.snapshot_repo.get_branch_snapshots(project.id),
            "local_snapshot": local, "pull_requests": prs or [],
            "updated_items": updated, "failed_items": failed,
            "preserved_existing": bool(failed and previous), "errors": failed,
        }

    @staticmethod
    def _git_work_state(snap, local, prs, branches, default_branch):
        if snap.latest_action_conclusion == "failure":
            return "actions_failed"
        if local and local.has_uncommitted_changes:
            return "uncommitted_changes"
        if local and local.unpushed_count > 0:
            return "unpushed_commits"
        if prs and any(p.get("state") == "open" for p in prs):
            return "under_review"
        if branches and any(b.get("name") != default_branch for b in branches):
            return "pr_required"
        return "clean" if local and local.is_git_repo else "unknown"

    @staticmethod
    def _classify_branch(name: str) -> str:
        if name in BRANCH_CATEGORIES:
            return BRANCH_CATEGORIES[name]
        for prefix, category in BRANCH_PREFIX_CATEGORIES.items():
            if name.startswith(prefix):
                return category
        return "未分類"

    @staticmethod
    def _recommend_branch_action(name: str) -> str:
        if name in ("main", "master"):
            return "安定状態を維持"
        if name == "develop":
            return "開発統合を管理"
        return "完了後にPRを確認"
