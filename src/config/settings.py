import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DB_PATH = BASE_DIR / "dev_status_board.db"

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_OWNER = os.getenv("GITHUB_OWNER", "")
GITHUB_API_BASE = "https://api.github.com"

ALLOWED_GIT_COMMANDS: list[list[str]] = [
    ["git", "rev-parse", "--is-inside-work-tree"],
    ["git", "branch", "--show-current"],
    ["git", "status", "--porcelain"],
    ["git", "rev-list", "--left-right", "--count"],
    ["git", "log", "-1", "--pretty=format:%H%n%s%n%an%n%ai"],
]

DOC_CHECK_PATHS = [
    "README.md",
    "docs/MVP.md",
    "docs/MVC.md",
    "docs/BEST_PRACTICES.md",
]

PHASE_PRIORITY = [
    "actions_failed",
    "uncommitted_changes",
    "unpushed_commits",
    "open_pr",
    "feature_branch",
    "mvc_designed",
    "mvp_spec",
    "readme_exists",
    "no_readme",
]

BRANCH_CATEGORIES = {
    "main": "安定版",
    "master": "安定版",
    "develop": "開発統合用",
}

BRANCH_PREFIX_CATEGORIES = {
    "feature/": "機能開発",
    "fix/": "修正",
    "docs/": "ドキュメント",
}
