import pytest

from src.controllers.project_controller import ProjectController
from src.models.project import Project
from src.repositories import database
from src.repositories.project_repository import ProjectRepository


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()
    return tmp_path / "test.db"


@pytest.fixture
def controller(isolated_db):
    return ProjectController()


def _seed_project(preferred_editor="cursor"):
    repo = ProjectRepository()
    return repo.create(Project(
        github_owner="o",
        github_repo="r",
        repo_url="https://github.com/o/r",
        description="test",
        preferred_editor=preferred_editor,
    ))


def test_update_preferred_editor_to_vscode(controller):
    project = _seed_project()
    result = controller.update_preferred_editor(project.id, "vscode")
    assert result.preferred_editor == "vscode"
    assert controller.get_project(project.id).preferred_editor == "vscode"


def test_update_preferred_editor_to_cursor(controller):
    project = _seed_project(preferred_editor="vscode")
    result = controller.update_preferred_editor(project.id, "cursor")
    assert result.preferred_editor == "cursor"
    assert controller.get_project(project.id).preferred_editor == "cursor"


def test_update_preferred_editor_persists_after_reload(controller):
    project = _seed_project()
    controller.update_preferred_editor(project.id, "vscode")
    reloaded = controller.get_project(project.id)
    assert reloaded.preferred_editor == "vscode"


def test_update_preferred_editor_nonexistent_project(controller, isolated_db):
    result = controller.update_preferred_editor(99999, "vscode")
    assert result is None


def test_update_preferred_editor_invalid_value(controller):
    project = _seed_project()
    with pytest.raises(ValueError):
        controller.update_preferred_editor(project.id, "vim")


def test_update_preferred_editor_does_not_break_other_fields(controller):
    project = _seed_project()
    original_repo = project.github_repo
    original_owner = project.github_owner
    original_desc = project.description

    controller.update_preferred_editor(project.id, "vscode")
    reloaded = controller.get_project(project.id)

    assert reloaded.github_repo == original_repo
    assert reloaded.github_owner == original_owner
    assert reloaded.description == original_desc
    assert reloaded.preferred_editor == "vscode"
