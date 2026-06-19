import pytest
from src.services.next_action_service import NextActionService
from src.models.project import Project
from src.models.repo_snapshot import RepoSnapshot
from src.models.local_git_snapshot import LocalGitSnapshot


@pytest.fixture
def service():
    return NextActionService()


@pytest.fixture
def project():
    return Project(id=1, github_owner="test", github_repo="repo", local_path="/tmp/repo")


def test_actions_failed(service, project):
    result = service.suggest(project, "actions_failed")
    assert "Actions" in result


def test_uncommitted_changes(service, project):
    result = service.suggest(project, "uncommitted_changes")
    assert "commit" in result


def test_unpushed_commits(service, project):
    result = service.suggest(project, "unpushed_commits")
    assert "push" in result


def test_open_pr(service, project):
    result = service.suggest(project, "open_pr")
    assert "Pull Request" in result


def test_no_local_path(service):
    project = Project(id=1, github_owner="test", github_repo="repo", local_path="")
    result = service.suggest(project, "readme_exists")
    assert "ローカルパス" in result


def test_no_readme(service, project):
    snap = RepoSnapshot(has_readme=False)
    result = service.suggest(project, "no_readme", repo_snapshot=snap)
    assert "README" in result


def test_no_mvp(service, project):
    snap = RepoSnapshot(has_readme=True, has_mvp_md=False)
    result = service.suggest(project, "readme_exists", repo_snapshot=snap)
    assert "MVP" in result


def test_no_mvc(service, project):
    snap = RepoSnapshot(has_readme=True, has_mvp_md=True, has_mvc_md=False)
    result = service.suggest(project, "mvp_spec", repo_snapshot=snap)
    assert "MVC" in result


def test_feature_branch_no_pr(service, project):
    snap = RepoSnapshot(open_pr_count=0)
    result = service.suggest(project, "feature_branch", repo_snapshot=snap)
    assert "Pull Request" in result


def test_not_git_repo(service, project):
    local = LocalGitSnapshot(path_exists=True, is_git_repo=False)
    result = service.suggest(project, "readme_exists", local_snapshot=local)
    assert "Gitリポジトリ" in result


def test_no_feature_branch_suggest_create(service, project):
    snap = RepoSnapshot(has_readme=True, has_mvp_md=True, has_mvc_md=True)
    result = service.suggest(project, "mvc_designed", repo_snapshot=snap, branches=["main"])
    assert "feature" in result
