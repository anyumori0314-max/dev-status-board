from datetime import datetime
from typing import Optional
from src.models.project import Project
from src.repositories.database import get_connection


class ProjectRepository:
    def create(self, project: Project) -> Project:
        conn = get_connection()
        try:
            now = datetime.now().isoformat()
            cursor = conn.execute(
                """INSERT INTO projects
                   (github_owner, github_repo, repo_url, description,
                    default_branch, local_path, preferred_editor,
                    cursor_enabled, is_tracking, project_phase, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (project.github_owner, project.github_repo, project.repo_url,
                 project.description, project.default_branch, project.local_path,
                 project.preferred_editor, project.cursor_enabled,
                 project.is_tracking, project.project_phase, now, now),
            )
            conn.commit()
            project.id = cursor.lastrowid
            project.created_at = now
            project.updated_at = now
            return project
        finally:
            conn.close()

    def find_by_id(self, project_id: int) -> Optional[Project]:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            if row is None:
                return None
            return self._row_to_project(row)
        finally:
            conn.close()

    def find_all_tracking(self) -> list[Project]:
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM projects WHERE is_tracking = 1 ORDER BY updated_at DESC"
            ).fetchall()
            return [self._row_to_project(r) for r in rows]
        finally:
            conn.close()

    def find_all(self) -> list[Project]:
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY updated_at DESC"
            ).fetchall()
            return [self._row_to_project(r) for r in rows]
        finally:
            conn.close()

    def update(self, project: Project) -> Project:
        conn = get_connection()
        try:
            now = datetime.now().isoformat()
            conn.execute(
                """UPDATE projects SET
                   github_owner=?, github_repo=?, repo_url=?, description=?,
                   default_branch=?, local_path=?, preferred_editor=?,
                   cursor_enabled=?, is_tracking=?, project_phase=?, last_opened_at=?, updated_at=?
                   WHERE id=?""",
                (project.github_owner, project.github_repo, project.repo_url,
                 project.description, project.default_branch, project.local_path,
                 project.preferred_editor, project.cursor_enabled,
                 project.is_tracking, project.project_phase, project.last_opened_at, now, project.id),
            )
            conn.commit()
            project.updated_at = now
            return project
        finally:
            conn.close()

    def delete(self, project_id: int) -> None:
        conn = get_connection()
        try:
            conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            conn.commit()
        finally:
            conn.close()

    def exists(self, owner: str, repo: str) -> bool:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT 1 FROM projects WHERE github_owner=? AND github_repo=?",
                (owner, repo),
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    def _row_to_project(self, row) -> Project:
        return Project(
            id=row["id"],
            github_owner=row["github_owner"],
            github_repo=row["github_repo"],
            repo_url=row["repo_url"],
            description=row["description"],
            default_branch=row["default_branch"],
            local_path=row["local_path"],
            preferred_editor=row["preferred_editor"],
            cursor_enabled=bool(row["cursor_enabled"]),
            is_tracking=bool(row["is_tracking"]),
            project_phase=row["project_phase"],
            last_opened_at=row["last_opened_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
