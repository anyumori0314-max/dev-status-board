import pytest
from unittest.mock import patch, MagicMock
from src.services.git_local_service import GitCommandNotAllowedError, GitLocalService


@pytest.fixture
def service():
    return GitLocalService()


def test_empty_local_path(service):
    snap = service.get_snapshot(1, "")
    assert snap.project_id == 1
    assert not snap.path_exists
    assert not snap.is_git_repo


def test_nonexistent_path(service):
    snap = service.get_snapshot(1, "/nonexistent/path/that/does/not/exist")
    assert not snap.path_exists
    assert not snap.is_git_repo


@patch("src.services.git_local_service.Path")
def test_path_exists_but_not_git(mock_path_cls, service):
    mock_path = MagicMock()
    mock_path.exists.return_value = True
    mock_path_cls.return_value = mock_path

    with patch.object(service, "_is_git_repo", return_value=False):
        snap = service.get_snapshot(1, "/some/path")
        assert snap.path_exists
        assert not snap.is_git_repo
        assert snap.current_branch == ""


@patch("src.services.git_local_service.Path")
def test_full_git_repo(mock_path_cls, service):
    mock_path = MagicMock()
    mock_path.exists.return_value = True
    mock_path_cls.return_value = mock_path

    with patch.object(service, "_is_git_repo", return_value=True), \
         patch.object(service, "_get_current_branch", return_value="feature/test"), \
         patch.object(service, "_get_status_porcelain", return_value="M file.py"), \
         patch.object(service, "_get_push_pull_counts", return_value=(2, 1)), \
         patch.object(service, "_get_latest_commit", return_value={
             "hash": "abc123", "message": "test commit",
             "author": "tester", "date": "2024-01-01",
         }):
        snap = service.get_snapshot(1, "/some/repo")
        assert snap.is_git_repo
        assert snap.current_branch == "feature/test"
        assert snap.has_uncommitted_changes
        assert snap.unpushed_count == 2
        assert snap.unpulled_count == 1
        assert snap.latest_commit_hash == "abc123"


def test_run_git_timeout(service):
    with patch("src.services.git_local_service.subprocess.run",
               side_effect=Exception("timeout")):
        output, ok = service._run_git(["git", "status", "--porcelain"], "/tmp")
        assert not ok
        assert output == ""


@pytest.mark.parametrize("args", [
    ["git", "add", "."], ["git", "commit"], ["git", "push"], ["git", "pull"],
    ["git", "merge"], ["git", "reset"], ["git", "checkout"], ["git", "clean"],
    ["git", "status"], ["cmd", "/c", "git status"],
])
def test_write_or_unapproved_git_commands_rejected(service, args):
    with pytest.raises(GitCommandNotAllowedError):
        service._run_git(args, ".")
