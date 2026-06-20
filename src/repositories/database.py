import json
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

            CREATE TABLE IF NOT EXISTS milestones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                github_number INTEGER NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                state TEXT NOT NULL DEFAULT 'open',
                open_issues INTEGER NOT NULL DEFAULT 0,
                closed_issues INTEGER NOT NULL DEFAULT 0,
                due_on TEXT NOT NULL DEFAULT '',
                html_url TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                snapshot_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );

            CREATE TABLE IF NOT EXISTS roadmap_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                github_number INTEGER NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                body TEXT NOT NULL DEFAULT '',
                state TEXT NOT NULL DEFAULT 'open',
                author TEXT NOT NULL DEFAULT '',
                assignees TEXT NOT NULL DEFAULT '',
                labels TEXT NOT NULL DEFAULT '',
                milestone_number INTEGER,
                milestone_title TEXT NOT NULL DEFAULT '',
                comments_count INTEGER NOT NULL DEFAULT 0,
                html_url TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL DEFAULT '',
                closed_at TEXT NOT NULL DEFAULT '',
                snapshot_at TEXT NOT NULL,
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

        ri_columns = {row["name"] for row in conn.execute("PRAGMA table_info(roadmap_issues)")}
        if "body" not in ri_columns:
            conn.execute("ALTER TABLE roadmap_issues ADD COLUMN body TEXT NOT NULL DEFAULT ''")
            ri_columns.add("body")
        if "author" not in ri_columns:
            conn.execute("ALTER TABLE roadmap_issues ADD COLUMN author TEXT NOT NULL DEFAULT ''")
            ri_columns.add("author")
        if "assignees" not in ri_columns:
            conn.execute("ALTER TABLE roadmap_issues ADD COLUMN assignees TEXT NOT NULL DEFAULT ''")
            ri_columns.add("assignees")
        if "comments_count" not in ri_columns:
            conn.execute("ALTER TABLE roadmap_issues ADD COLUMN comments_count INTEGER NOT NULL DEFAULT 0")
            ri_columns.add("comments_count")
        if "closed_at" not in ri_columns:
            conn.execute("ALTER TABLE roadmap_issues ADD COLUMN closed_at TEXT NOT NULL DEFAULT ''")
            ri_columns.add("closed_at")

        # Migrate old singular assignee values using parameterized JSON encoding.
        if "assignee" in ri_columns and "assignees" in ri_columns:
            legacy_assignees = conn.execute("""
                SELECT id, assignee FROM roadmap_issues
                WHERE assignee != '' AND assignees = ''
            """).fetchall()
            for row in legacy_assignees:
                conn.execute(
                    "UPDATE roadmap_issues SET assignees=? WHERE id=?",
                    (json.dumps([row["assignee"]], ensure_ascii=False), row["id"]),
                )

        ms_columns = {row["name"] for row in conn.execute("PRAGMA table_info(milestones)")}
        if "created_at" not in ms_columns:
            conn.execute("ALTER TABLE milestones ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")
            ms_columns.add("created_at")
        if "updated_at" not in ms_columns:
            conn.execute("ALTER TABLE milestones ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''")
            ms_columns.add("updated_at")

        _deduplicate_and_add_unique(conn)
        _create_indexes(conn)

        conn.commit()
    except Exception:
        conn.rollback()
        raise

def _deduplicate_and_add_unique(conn: sqlite3.Connection) -> None:
    indexes = {row["name"] for row in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index'"
    )}

    if "uq_roadmap_issues_project_number" not in indexes:
        dupes = conn.execute("""
            SELECT project_id, github_number, COUNT(*) as cnt
            FROM roadmap_issues
            GROUP BY project_id, github_number
            HAVING cnt > 1
        """).fetchall()
        for row in dupes:
            keep = conn.execute("""
                SELECT id FROM roadmap_issues
                WHERE project_id=? AND github_number=?
                ORDER BY snapshot_at DESC LIMIT 1
            """, (row["project_id"], row["github_number"])).fetchone()
            if keep:
                conn.execute("""
                    DELETE FROM roadmap_issues
                    WHERE project_id=? AND github_number=? AND id!=?
                """, (row["project_id"], row["github_number"], keep["id"]))
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS uq_roadmap_issues_project_number
            ON roadmap_issues(project_id, github_number)
        """)

    if "uq_milestones_project_number" not in indexes:
        dupes = conn.execute("""
            SELECT project_id, github_number, COUNT(*) as cnt
            FROM milestones
            GROUP BY project_id, github_number
            HAVING cnt > 1
        """).fetchall()
        for row in dupes:
            keep = conn.execute("""
                SELECT id FROM milestones
                WHERE project_id=? AND github_number=?
                ORDER BY snapshot_at DESC LIMIT 1
            """, (row["project_id"], row["github_number"])).fetchone()
            if keep:
                conn.execute("""
                    DELETE FROM milestones
                    WHERE project_id=? AND github_number=? AND id!=?
                """, (row["project_id"], row["github_number"], keep["id"]))
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS uq_milestones_project_number
            ON milestones(project_id, github_number)
        """)


def _create_indexes(conn: sqlite3.Connection) -> None:
    statements = (
        "CREATE INDEX IF NOT EXISTS idx_roadmap_issues_project_id ON roadmap_issues(project_id)",
        "CREATE INDEX IF NOT EXISTS idx_roadmap_issues_state ON roadmap_issues(state)",
        "CREATE INDEX IF NOT EXISTS idx_roadmap_issues_milestone_number ON roadmap_issues(milestone_number)",
        "CREATE INDEX IF NOT EXISTS idx_roadmap_issues_updated_at ON roadmap_issues(updated_at)",
        "CREATE INDEX IF NOT EXISTS idx_milestones_project_id ON milestones(project_id)",
        "CREATE INDEX IF NOT EXISTS idx_milestones_state ON milestones(state)",
    )
    for statement in statements:
        conn.execute(statement)
