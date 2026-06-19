from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class RepoSnapshot:
    id: Optional[int] = None
    project_id: int = 0
    default_branch: str = "main"
    open_pr_count: int = 0
    open_issue_count: int = 0
    latest_action_status: str = ""
    latest_action_conclusion: str = ""
    latest_action_name: str = ""
    latest_action_url: str = ""
    latest_action_branch: str = ""
    latest_action_run_at: str = ""
    has_readme: bool = False
    has_mvp_md: bool = False
    has_mvc_md: bool = False
    has_best_practices_md: bool = False
    phase: str = ""
    git_work_state: str = "unknown"
    next_action: str = ""
    snapshot_at: str = field(default_factory=lambda: datetime.now().isoformat())
