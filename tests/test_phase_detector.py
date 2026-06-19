import pytest
from src.services.phase_detector import PhaseDetector
from src.models.repo_snapshot import RepoSnapshot
from src.models.local_git_snapshot import LocalGitSnapshot


@pytest.fixture
def detector():
    return PhaseDetector()


def test_actions_failed(detector):
    snap = RepoSnapshot(latest_action_conclusion="failure")
    assert detector.detect(repo_snapshot=snap) == "actions_failed"


def test_uncommitted_changes(detector):
    local = LocalGitSnapshot(has_uncommitted_changes=True)
    assert detector.detect(local_snapshot=local) == "uncommitted_changes"


def test_unpushed_commits(detector):
    local = LocalGitSnapshot(unpushed_count=3)
    assert detector.detect(local_snapshot=local) == "unpushed_commits"


def test_open_pr(detector):
    snap = RepoSnapshot(open_pr_count=1)
    assert detector.detect(repo_snapshot=snap) == "open_pr"


def test_open_pr_from_pull_requests(detector):
    prs = [{"state": "open", "merged_at": None}]
    assert detector.detect(pull_requests=prs) == "open_pr"


def test_feature_branch(detector):
    branches = ["main", "feature/login"]
    assert detector.detect(branches=branches) == "feature_branch"


def test_mvc_designed(detector):
    snap = RepoSnapshot(has_readme=True, has_mvp_md=True, has_mvc_md=True)
    assert detector.detect(repo_snapshot=snap) == "mvc_designed"


def test_mvp_spec(detector):
    snap = RepoSnapshot(has_readme=True, has_mvp_md=True, has_mvc_md=False)
    assert detector.detect(repo_snapshot=snap) == "mvp_spec"


def test_readme_exists(detector):
    snap = RepoSnapshot(has_readme=True)
    assert detector.detect(repo_snapshot=snap) == "readme_exists"


def test_no_readme(detector):
    snap = RepoSnapshot(has_readme=False)
    assert detector.detect(repo_snapshot=snap) == "no_readme"


def test_no_data(detector):
    assert detector.detect() == "no_readme"


def test_priority_actions_over_uncommitted(detector):
    snap = RepoSnapshot(latest_action_conclusion="failure")
    local = LocalGitSnapshot(has_uncommitted_changes=True)
    assert detector.detect(repo_snapshot=snap, local_snapshot=local) == "actions_failed"


def test_priority_uncommitted_over_unpushed(detector):
    local = LocalGitSnapshot(has_uncommitted_changes=True, unpushed_count=2)
    assert detector.detect(local_snapshot=local) == "uncommitted_changes"


def test_priority_unpushed_over_open_pr(detector):
    snap = RepoSnapshot(open_pr_count=1)
    local = LocalGitSnapshot(unpushed_count=2)
    assert detector.detect(repo_snapshot=snap, local_snapshot=local) == "unpushed_commits"


def test_get_label(detector):
    assert detector.get_label("actions_failed") == "CI失敗 - 修正が必要"
    assert detector.get_label("no_readme") == "初期準備不足"
    assert detector.get_label("unknown") == "unknown"
