from dataclasses import dataclass
from typing import Optional


@dataclass
class LaunchAction:
    action_type: str = ""
    target_path: str = ""
    target_url: str = ""
    is_available: bool = False
    warning_message: str = ""
    project_id: Optional[int] = None
