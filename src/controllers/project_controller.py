from src.models.project import Project
from src.repositories.project_repository import ProjectRepository
from src.services.github_client import GitHubClient
from src.repositories.snapshot_repository import SnapshotRepository
from src.models.project import PROJECT_PHASES


class ProjectController:
    def __init__(self):
        self.repo = ProjectRepository()
        self.github = GitHubClient()
        self.snapshots = SnapshotRepository()

    def fetch_github_repos(self, owner: str = "") -> list[dict]:
        return self.github.get_repos(owner)

    def register_project(
        self,
        owner: str,
        repo_name: str,
        repo_url: str,
        description: str,
        default_branch: str,
        local_path: str = "",
    ) -> Project:
        project = Project(
            github_owner=owner,
            github_repo=repo_name,
            repo_url=repo_url,
            description=description,
            default_branch=default_branch,
            local_path=local_path,
        )
        return self.repo.create(project)

    def get_all_projects(self) -> list[Project]:
        return self.repo.find_all()

    def get_tracking_projects(self) -> list[Project]:
        return self.repo.find_all_tracking()

    def get_project(self, project_id: int) -> Project | None:
        return self.repo.find_by_id(project_id)

    def update_project(self, project: Project) -> Project:
        return self.repo.update(project)

    def is_registered(self, owner: str, repo: str) -> bool:
        return self.repo.exists(owner, repo)

    def update_preferred_editor(self, project_id: int, preferred_editor: str) -> Project | None:
        if preferred_editor not in ("cursor", "vscode"):
            raise ValueError("不正なpreferred_editorです")
        project = self.repo.find_by_id(project_id)
        if project is None:
            return None
        project.preferred_editor = preferred_editor
        return self.repo.update(project)

    def update_local_path(self, project_id: int, local_path: str) -> Project | None:
        project = self.repo.find_by_id(project_id)
        if project is None:
            return None
        project.local_path = local_path
        return self.repo.update(project)

    def update_project_phase(self, project_id: int, project_phase: str) -> Project | None:
        if project_phase not in PROJECT_PHASES:
            raise ValueError("不正なproject_phaseです")
        project = self.repo.find_by_id(project_id)
        if project is None:
            return None
        project.project_phase = project_phase
        return self.repo.update(project)

    def get_project_status(self, project_id: int) -> dict:
        return {
            "repo_snapshot": self.snapshots.get_latest_repo_snapshot(project_id),
            "local_snapshot": self.snapshots.get_latest_local_snapshot(project_id),
            "branches": self.snapshots.get_branch_snapshots(project_id),
        }

    def get_pull_requests(self, project: Project) -> list[dict]:
        return self.github.get_pull_requests(project.github_owner, project.github_repo, "all")

    def toggle_tracking(self, project_id: int) -> Project | None:
        project = self.repo.find_by_id(project_id)
        if project is None:
            return None
        project.is_tracking = not project.is_tracking
        return self.repo.update(project)
