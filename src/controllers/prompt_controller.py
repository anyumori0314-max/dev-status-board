from src.models.project import Project
from src.services.prompt_generator import PromptGenerator
from src.repositories.snapshot_repository import SnapshotRepository


class PromptController:
    def __init__(self):
        self.generator = PromptGenerator()
        self.snapshot_repo = SnapshotRepository()

    def generate_all_prompts(self, project: Project) -> dict[str, str]:
        repo_snap = self.snapshot_repo.get_latest_repo_snapshot(project.id)
        local_snap = self.snapshot_repo.get_latest_local_snapshot(project.id)

        phase = repo_snap.phase if repo_snap else "no_readme"
        next_action = repo_snap.next_action if repo_snap else ""

        prompts = {
            "claude_code": self.generator.generate_claude_code_prompt(
                project, phase, next_action, repo_snap, local_snap
            ),
            "codex_test": self.generator.generate_codex_test_prompt(
                project, phase, next_action, repo_snap, local_snap
            ),
            "codex_best_practices": self.generator.generate_codex_best_practices_prompt(
                project, phase, repo_snap
            ),
        }

        for prompt_type, text in prompts.items():
            self.snapshot_repo.save_prompt(project.id, prompt_type, text)

        return prompts
