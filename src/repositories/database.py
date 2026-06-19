import sqlite3
from src.config.settings import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                github_owner TEXT NOT NULL,
                github_repo TEXT NOT NULL,
                repo_url TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                default_branch TEXT NOT NULL DEFAULT 'main',
                local_path TEXT NOT NULL DEFAULT '',
                preferred_editor TEXT NOT NULL DEFAULT 'cursor',
                cursor_enabled INTEGER NOT NULL DEFAULT 1,
                is_tracking INTEGER NOT NULL DEFAULT 1,
                project_phase TEXT NOT NULL DEFAULT 'idea',
                last_opened_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(github_owner, github_repo)
            );

            CREATE TABLE IF NOT EXISTS repo_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                default_branch TEXT NOT NULL DEFAULT 'main',
                open_pr_count INTEGER NOT NULL DEFAULT 0,
                open_issue_count INTEGER NOT NULL DEFAULT 0,
                latest_action_status TEXT NOT NULL DEFAULT '',
                latest_action_conclusion TEXT NOT NULL DEFAULT '',
                latest_action_name TEXT NOT NULL DEFAULT '',
                latest_action_url TEXT NOT NULL DEFAULT '',
                latest_action_branch TEXT NOT NULL DEFAULT '',
                latest_action_run_at TEXT NOT NULL DEFAULT '',
                has_readme INTEGER NOT NULL DEFAULT 0,
                has_mvp_md INTEGER NOT NULL DEFAULT 0,
                has_mvc_md INTEGER NOT NULL DEFAULT 0,
                has_best_practices_md INTEGER NOT NULL DEFAULT 0,
                phase TEXT NOT NULL DEFAULT '',
                git_work_state TEXT NOT NULL DEFAULT 'unknown',
                next_action TEXT NOT NULL DEFAULT '',
                snapshot_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );

            CREATE TABLE IF NOT EXISTS branch_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                branch_name TEXT NOT NULL,
                is_default INTEGER NOT NULL DEFAULT 0,
                is_protected INTEGER NOT NULL DEFAULT 0,
                latest_commit_sha TEXT NOT NULL DEFAULT '',
                latest_commit_message TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                has_open_pr INTEGER NOT NULL DEFAULT 0,
                category TEXT NOT NULL DEFAULT '',
                recommended_action TEXT NOT NULL DEFAULT '',
                snapshot_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );

            CREATE TABLE IF NOT EXISTS local_git_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                path_exists INTEGER NOT NULL DEFAULT 0,
                is_git_repo INTEGER NOT NULL DEFAULT 0,
                current_branch TEXT NOT NULL DEFAULT '',
                has_uncommitted_changes INTEGER NOT NULL DEFAULT 0,
                uncommitted_details TEXT NOT NULL DEFAULT '',
                unpushed_count INTEGER NOT NULL DEFAULT 0,
                unpulled_count INTEGER NOT NULL DEFAULT 0,
                latest_commit_hash TEXT NOT NULL DEFAULT '',
                latest_commit_message TEXT NOT NULL DEFAULT '',
                latest_commit_author TEXT NOT NULL DEFAULT '',
                latest_commit_date TEXT NOT NULL DEFAULT '',
                snapshot_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );

            CREATE TABLE IF NOT EXISTS generated_prompts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                prompt_type TEXT NOT NULL,
                prompt_text TEXT NOT NULL,
                generated_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );
        """)
        conn.commit()
        _migrate(conn)
    finally:
        conn.close()


def _migrate(conn: sqlite3.Connection) -> None:
    try:
        conn.execute("BEGIN")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(projects)")}
        if "project_phase" not in columns:
            conn.execute("ALTER TABLE projects ADD COLUMN project_phase TEXT NOT NULL DEFAULT 'idea'")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(repo_snapshots)")}
        if "git_work_state" not in columns:
            conn.execute("ALTER TABLE repo_snapshots ADD COLUMN git_work_state TEXT NOT NULL DEFAULT 'unknown'")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
