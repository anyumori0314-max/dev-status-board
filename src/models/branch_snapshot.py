from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class BranchSnapshot:
    id: Optional[int] = None
    project_id: int = 0
    branch_name: str = ""
    is_default: bool = False
    is_protected: bool = False
    latest_commit_sha: str = ""
    latest_commit_message: str = ""
    updated_at: str = ""
    has_open_pr: bool = False
    category: str = ""
    recommended_action: str = ""
    snapshot_at: str = field(default_factory=lambda: datetime.now().isoformat())
