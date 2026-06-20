from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Milestone:
    id: Optional[int] = None
    project_id: int = 0
    github_number: int = 0
    title: str = ""
    description: str = ""
    state: str = "open"
    open_issues: int = 0
    closed_issues: int = 0
    due_on: str = ""
    html_url: str = ""
    created_at: str = ""
    updated_at: str = ""
    snapshot_at: str = field(default_factory=lambda: datetime.now().isoformat())
