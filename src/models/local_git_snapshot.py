from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class LocalGitSnapshot:
    id: Optional[int] = None
    project_id: int = 0
    path_exists: bool = False
    is_git_repo: bool = False
    current_branch: str = ""
    has_uncommitted_changes: bool = False
    uncommitted_details: str = ""
    unpushed_count: int = 0
    unpulled_count: int = 0
    latest_commit_hash: str = ""
    latest_commit_message: str = ""
    latest_commit_author: str = ""
    latest_commit_date: str = ""
    snapshot_at: str = field(default_factory=lambda: datetime.now().isoformat())
