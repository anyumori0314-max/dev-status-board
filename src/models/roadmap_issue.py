from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class RoadmapIssue:
    id: Optional[int] = None
    project_id: int = 0
    github_number: int = 0
    title: str = ""
    body: str = ""
    state: str = "open"
    author: str = ""
    assignees: str = ""
    labels: str = ""
    milestone_number: Optional[int] = None
    milestone_title: str = ""
    comments_count: int = 0
    html_url: str = ""
    created_at: str = ""
    updated_at: str = ""
    closed_at: str = ""
    snapshot_at: str = field(default_factory=lambda: datetime.now().isoformat())
