import pytest

from src.models.project import Project
from src.repositories import database
from src.repositories.project_repository import ProjectRepository


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()
    return tmp_path / "test.db"


def _create_project(repo, owner="o", github_repo="r", preferred_editor="cursor"):
    return repo.create(Project(
        github_owner=owner,
        github_repo=github_repo,
        preferred_editor=preferred_editor,
    ))


def test_preferred_editor_save_and_reload(isolated_db):
    repo = ProjectRepository()
    project = _create_project(repo)
    assert repo.find_by_id(project.id).preferred_editor == "cursor"

    project.preferred_editor = "vscode"
    repo.update(project)
    reloaded = repo.find_by_id(project.id)
    assert reloaded.preferred_editor == "vscode"


def test_preferred_editor_revert_to_cursor(isolated_db):
    repo = ProjectRepository()
    project = _create_project(repo, preferred_editor="vscode")
    assert repo.find_by_id(project.id).preferred_editor == "vscode"

    project.preferred_editor = "cursor"
    repo.update(project)
    assert repo.find_by_id(project.id).preferred_editor == "cursor"


def test_preferred_editor_isolation_between_projects(isolated_db):
    repo = ProjectRepository()
    p1 = _create_project(repo, owner="a", github_repo="r1", preferred_editor="cursor")
    p2 = _create_project(repo, owner="b", github_repo="r2", preferred_editor="cursor")

    p1.preferred_editor = "vscode"
    repo.update(p1)

    assert repo.find_by_id(p1.id).preferred_editor == "vscode"
    assert repo.find_by_id(p2.id).preferred_editor == "cursor"
