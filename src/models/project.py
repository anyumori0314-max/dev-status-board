from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


PROJECT_PHASES = [
    "idea",
    "planning",
    "mvp_design",
    "mvp_implementation",
    "mvp_verification",
    "mvp_completed",
    "feature_development",
    "maintenance",
    "paused",
    "completed",
]

GIT_WORK_STATES = [
    "clean",
    "uncommitted_changes",
    "unpushed_commits",
    "pr_required",
    "under_review",
    "actions_failed",
    "main_reflected",
    "unknown",
]


@dataclass
class Project:
    id: Optional[int] = None
    github_owner: str = ""
    github_repo: str = ""
    repo_url: str = ""
    description: str = ""
    default_branch: str = "main"
    local_path: str = ""
    preferred_editor: str = "cursor"
    cursor_enabled: bool = True
    is_tracking: bool = True
    project_phase: str = "idea"
    last_opened_at: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
