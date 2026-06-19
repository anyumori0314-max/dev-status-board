import sqlite3
from unittest.mock import MagicMock

import pytest

from src.controllers.sync_controller import SyncController
from src.models.branch_snapshot import BranchSnapshot
from src.models.project import Project
from src.models.repo_snapshot import RepoSnapshot
from src.repositories import database
from src.repositories.project_repository import ProjectRepository
from src.repositories.snapshot_repository import SnapshotRepository


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()
    return tmp_path / "test.db"


def test_initialization_reinitialization_and_project_crud(isolated_db):
    database.init_db()
    repo = ProjectRepository()
    project = repo.create(Project(github_owner="o", github_repo="r", project_phase="mvp_completed"))
    assert repo.find_by_id(project.id).project_phase == "mvp_completed"
    project.project_phase = "feature_development"
    repo.update(project)
    assert repo.find_by_id(project.id).project_phase == "feature_development"
    with pytest.raises(sqlite3.IntegrityError):
        repo.create(Project(github_owner="o", github_repo="r"))


def test_existing_database_migration_preserves_data(tmp_path, monkeypatch):
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.executescript("""
      CREATE TABLE projects (id INTEGER PRIMARY KEY, github_owner TEXT NOT NULL, github_repo TEXT NOT NULL,
        repo_url TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '', default_branch TEXT NOT NULL DEFAULT 'main',
        local_path TEXT NOT NULL DEFAULT '', preferred_editor TEXT NOT NULL DEFAULT 'cursor', cursor_enabled INTEGER NOT NULL DEFAULT 1,
        is_tracking INTEGER NOT NULL DEFAULT 1, last_opened_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        UNIQUE(github_owner, github_repo));
      CREATE TABLE repo_snapshots (id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, default_branch TEXT NOT NULL DEFAULT 'main',
        open_pr_count INTEGER NOT NULL DEFAULT 0, open_issue_count INTEGER NOT NULL DEFAULT 0, latest_action_status TEXT NOT NULL DEFAULT '',
        latest_action_conclusion TEXT NOT NULL DEFAULT '', latest_action_name TEXT NOT NULL DEFAULT '', latest_action_url TEXT NOT NULL DEFAULT '',
        latest_action_branch TEXT NOT NULL DEFAULT '', latest_action_run_at TEXT NOT NULL DEFAULT '', has_readme INTEGER NOT NULL DEFAULT 0,
        has_mvp_md INTEGER NOT NULL DEFAULT 0, has_mvc_md INTEGER NOT NULL DEFAULT 0, has_best_practices_md INTEGER NOT NULL DEFAULT 0,
        phase TEXT NOT NULL DEFAULT '', next_action TEXT NOT NULL DEFAULT '', snapshot_at TEXT NOT NULL);
      INSERT INTO projects VALUES (1,'o','r','','','main','','cursor',1,1,NULL,'c','u');
    """)
    conn.commit(); conn.close()
    monkeypatch.setattr(database, "DB_PATH", path)
    database.init_db(); database.init_db()
    conn = database.get_connection()
    assert conn.execute("SELECT github_repo, project_phase FROM projects").fetchone()["github_repo"] == "r"
    assert "git_work_state" in {row["name"] for row in conn.execute("PRAGMA table_info(repo_snapshots)")}
    conn.close()


def test_branch_cache_replace_clear_and_rollback(isolated_db):
    projects = ProjectRepository()
    project = projects.create(Project(github_owner="o", github_repo="r"))
    snapshots = SnapshotRepository()
    snapshots.replace_branch_snapshots(project.id, [BranchSnapshot(project_id=project.id, branch_name="old")])
    snapshots.replace_branch_snapshots(project.id, [BranchSnapshot(project_id=project.id, branch_name="new")])
    assert [b.branch_name for b in snapshots.get_branch_snapshots(project.id)] == ["new"]
    snapshots.replace_branch_snapshots(project.id, [])
    assert snapshots.get_branch_snapshots(project.id) == []
    snapshots.replace_branch_snapshots(project.id, [BranchSnapshot(project_id=project.id, branch_name="kept")])
    conn = database.get_connection()
    conn.execute("CREATE TRIGGER reject_bad BEFORE INSERT ON branch_snapshots WHEN NEW.branch_name='bad' BEGIN SELECT RAISE(ABORT,'bad'); END")
    conn.commit(); conn.close()
    with pytest.raises(sqlite3.IntegrityError):
        snapshots.replace_branch_snapshots(project.id, [BranchSnapshot(project_id=project.id, branch_name="bad")])
    assert [b.branch_name for b in snapshots.get_branch_snapshots(project.id)] == ["kept"]


class FakeSnapshots:
    def __init__(self, previous=None): self.previous, self.saved, self.branches = previous, [], []
    def get_latest_repo_snapshot(self, _): return self.previous
    def save_repo_snapshot(self, snap): self.saved.append(snap)
    def replace_branch_snapshots(self, _, branches): self.branches = branches
    def get_branch_snapshots(self, _): return self.branches
    def save_local_git_snapshot(self, _): pass


class FakeGitHub:
    def get_pull_requests(self, *args): return []
    def get_open_issues(self, *args): return []
    def get_workflow_runs(self, *args): return []
    def file_exists(self, *args): return True
    def get_branches(self, *args): return []


def test_sync_success_zero_clears_branch_cache():
    store = FakeSnapshots(); store.branches = [MagicMock()]
    result = SyncController(FakeGitHub(), snapshot_repo=store).sync_project(Project(id=1, github_owner="o", github_repo="r"))
    assert result["status"] == "success" and store.branches == [] and len(store.saved) == 1


def test_sync_partial_preserves_failed_values():
    previous = RepoSnapshot(project_id=1, open_issue_count=9, has_readme=True)
    store = FakeSnapshots(previous)
    api = FakeGitHub()
    api.get_open_issues = MagicMock(side_effect=RuntimeError("secret response omitted"))
    result = SyncController(api, snapshot_repo=store).sync_project(Project(id=1, github_owner="o", github_repo="r", project_phase="feature_development"))
    assert result["status"] == "partial_success"
    assert store.saved[0].open_issue_count == 9 and store.saved[0].phase == "feature_development"
    assert result["preserved_existing"]


def test_sync_all_failure_does_not_save_snapshot():
    store = FakeSnapshots(RepoSnapshot(project_id=1, open_pr_count=4))
    api = FakeGitHub()
    for name in ("get_pull_requests", "get_open_issues", "get_workflow_runs", "file_exists", "get_branches"):
        setattr(api, name, MagicMock(side_effect=RuntimeError("failed")))
    result = SyncController(api, snapshot_repo=store).sync_project(Project(id=1, github_owner="o", github_repo="r"))
    assert result["status"] == "failure" and store.saved == []
    assert result["repo_snapshot"].open_pr_count == 4


def test_merged_pr_does_not_change_manual_project_phase():
    store = FakeSnapshots()
    api = FakeGitHub()
    api.get_pull_requests = MagicMock(return_value=[{"state": "closed", "merged_at": "2026-01-01"}])
    project = Project(id=1, github_owner="o", github_repo="r", project_phase="mvp_completed")
    SyncController(api, snapshot_repo=store).sync_project(project)
    assert project.project_phase == "mvp_completed"
    assert store.saved[0].phase == "mvp_completed"


@pytest.mark.parametrize("expected,local,conclusion,prs,branches", [
    ("actions_failed", None, "failure", [], []),
    ("uncommitted_changes", MagicMock(has_uncommitted_changes=True, unpushed_count=0, is_git_repo=True), "", [], []),
    ("unpushed_commits", MagicMock(has_uncommitted_changes=False, unpushed_count=1, is_git_repo=True), "", [], []),
    ("under_review", None, "", [{"state":"open"}], []),
    ("pr_required", None, "", [], [{"name":"feature/x"}]),
    ("clean", MagicMock(has_uncommitted_changes=False, unpushed_count=0, is_git_repo=True), "", [], []),
])
def test_git_work_state(expected, local, conclusion, prs, branches):
    snap = RepoSnapshot(latest_action_conclusion=conclusion)
    assert SyncController._git_work_state(snap, local, prs, branches, "main") == expected
