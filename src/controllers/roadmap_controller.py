from src.models.project import Project
from src.repositories.roadmap_repository import RoadmapRepository
from src.repositories.snapshot_repository import SnapshotRepository
from src.services.roadmap_service import (
    RoadmapService, RoadmapSummary, IssueDisplay,
)


class RoadmapController:
    def __init__(self, service: RoadmapService | None = None, repo: RoadmapRepository | None = None):
        self.service = service or RoadmapService()
        self.repo = repo or RoadmapRepository()
        self.snapshot_repo = SnapshotRepository()

    def sync_roadmap(self, project: Project) -> dict:
        updated: list[str] = []
        failed: list[str] = []

        try:
            milestones = self.service.fetch_milestones(project.github_owner, project.github_repo)
            for m in milestones:
                m.project_id = project.id
            self.repo.replace_milestones(project.id, milestones)
            updated.append("milestones")
        except Exception as exc:
            failed.append(f"milestones: {exc}")

        try:
            issues = self.service.fetch_issues(project.github_owner, project.github_repo)
            for issue in issues:
                issue.project_id = project.id
            self.repo.replace_roadmap_issues(project.id, issues)
            updated.append("issues")
        except Exception as exc:
            failed.append(f"issues: {exc}")

        status = "success" if not failed else ("partial_success" if updated else "failure")
        return {
            "status": status,
            "updated_items": updated,
            "failed_items": failed,
        }

    def get_roadmap_data(self, project_id: int) -> dict:
        milestones = self.repo.get_milestones(project_id)
        issues = self.repo.get_roadmap_issues(project_id)
        grouped = self.service.group_issues_by_milestone(milestones, issues)
        return {
            "milestones": milestones,
            "issues": issues,
            "grouped": grouped,
        }

    def get_roadmap_summary(self, project_id: int, sync_result: dict | None = None) -> RoadmapSummary:
        milestones = self.repo.get_milestones(project_id)
        issues = self.repo.get_roadmap_issues(project_id)
        return self.service.build_summary(issues, milestones, sync_result)

    def get_filtered_issues(
        self,
        project_id: int,
        state: str = "",
        milestone_title: str = "",
        status_label: str = "",
        priority: str = "",
        issue_type: str = "",
        keyword: str = "",
    ) -> list[IssueDisplay]:
        issues = self.repo.get_roadmap_issues(project_id, state=state)
        result = []
        for issue in issues:
            display = self.service.build_issue_display(issue)
            if milestone_title and issue.milestone_title != milestone_title:
                continue
            if status_label and display.parsed_labels.status_label != status_label:
                continue
            if priority and display.parsed_labels.priority != priority:
                continue
            if issue_type and display.parsed_labels.issue_type != issue_type:
                continue
            if keyword:
                kw = keyword.lower()
                searchable = f"#{issue.github_number} {issue.title} {issue.body}".lower()
                if kw not in searchable:
                    continue
            result.append(display)
        return result

    def get_issue_detail(self, project_id: int, issue_number: int) -> IssueDisplay | None:
        issue = self.repo.get_roadmap_issue_by_number(project_id, issue_number)
        if not issue:
            return None
        return self.service.build_issue_display(issue)

    def generate_issue_claude_prompt(self, project: Project, issue_number: int) -> str:
        issue = self.repo.get_roadmap_issue_by_number(project.id, issue_number)
        if not issue:
            return ""
        milestones = self.repo.get_milestones(project.id)
        local_snap = self.snapshot_repo.get_latest_local_snapshot(project.id)
        current_branch = local_snap.current_branch if local_snap else ""
        repo_snap = self.snapshot_repo.get_latest_repo_snapshot(project.id)
        git_work_state = repo_snap.git_work_state if repo_snap else "unknown"
        return self.service.generate_claude_code_issue_prompt(
            project_name=project.github_repo,
            local_path=project.local_path,
            current_branch=current_branch,
            issue=issue,
            milestones=milestones,
            git_work_state=git_work_state,
        )

    def generate_issue_codex_prompt(self, project: Project, issue_number: int) -> str:
        issue = self.repo.get_roadmap_issue_by_number(project.id, issue_number)
        if not issue:
            return ""
        return self.service.generate_codex_review_issue_prompt(issue)

    def get_branch_name(self, project_id: int, issue_number: int) -> str:
        issue = self.repo.get_roadmap_issue_by_number(project_id, issue_number)
        if not issue:
            return ""
        return self.service.generate_branch_name(issue)

    def get_git_switch_command(self, project_id: int, issue_number: int) -> str:
        branch_name = self.get_branch_name(project_id, issue_number)
        if not branch_name:
            return ""
        return self.service.generate_git_switch_command(branch_name)

    def get_dashboard_roadmap_summary(self, project_id: int) -> dict:
        milestones = self.repo.get_milestones(project_id)
        issues = self.repo.get_roadmap_issues(project_id)
        summary = self.service.build_summary(issues, milestones)
        current_milestone_progress = 0.0
        open_milestones = [m for m in summary.milestone_progress if m.milestone.state == "open"]
        if open_milestones:
            current_milestone_progress = open_milestones[0].progress

        return {
            "open_issue_count": summary.open_issue_count,
            "current_issue": summary.current_issue,
            "blocker_count": summary.blocker_count,
            "next_issue": summary.next_issue,
            "current_milestone_progress": current_milestone_progress,
            "has_data": bool(issues or milestones),
        }
