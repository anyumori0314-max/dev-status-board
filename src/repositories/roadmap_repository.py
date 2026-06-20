import json
from datetime import datetime
from typing import Optional
from src.models.milestone import Milestone
from src.models.roadmap_issue import RoadmapIssue
from src.repositories.database import get_connection


class RoadmapRepository:
    def replace_milestones(self, project_id: int, milestones: list[Milestone]) -> None:
        conn = get_connection()
        try:
            conn.execute("BEGIN")
            conn.execute("DELETE FROM milestones WHERE project_id=?", (project_id,))
            now = datetime.now().isoformat()
            for m in milestones:
                conn.execute(
                    """INSERT INTO milestones
                       (project_id, github_number, title, description,
                        state, open_issues, closed_issues,
                        due_on, html_url, created_at, updated_at, snapshot_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (project_id, m.github_number, m.title, m.description,
                     m.state, m.open_issues, m.closed_issues,
                     m.due_on, m.html_url, m.created_at, m.updated_at, now),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_milestones(self, project_id: int) -> list[Milestone]:
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM milestones WHERE project_id=? ORDER BY state, due_on, github_number",
                (project_id,),
            ).fetchall()
            return [self._row_to_milestone(r) for r in rows]
        finally:
            conn.close()

    def get_milestone_by_number(self, project_id: int, milestone_number: int) -> Optional[Milestone]:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM milestones WHERE project_id=? AND github_number=?",
                (project_id, milestone_number),
            ).fetchone()
            return self._row_to_milestone(row) if row else None
        finally:
            conn.close()

    def replace_roadmap_issues(self, project_id: int, issues: list[RoadmapIssue]) -> None:
        conn = get_connection()
        try:
            conn.execute("BEGIN")
            conn.execute("DELETE FROM roadmap_issues WHERE project_id=?", (project_id,))
            now = datetime.now().isoformat()
            for issue in issues:
                conn.execute(
                    """INSERT INTO roadmap_issues
                       (project_id, github_number, title, body, state,
                        author, assignees, labels,
                        milestone_number, milestone_title,
                        comments_count, html_url,
                        created_at, updated_at, closed_at, snapshot_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (project_id, issue.github_number, issue.title, issue.body,
                     issue.state, issue.author, issue.assignees, issue.labels,
                     issue.milestone_number, issue.milestone_title,
                     issue.comments_count, issue.html_url,
                     issue.created_at, issue.updated_at, issue.closed_at, now),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_roadmap_issues(self, project_id: int, state: str = "") -> list[RoadmapIssue]:
        conn = get_connection()
        try:
            if state:
                rows = conn.execute(
                    "SELECT * FROM roadmap_issues WHERE project_id=? AND state=? ORDER BY state, github_number",
                    (project_id, state),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM roadmap_issues WHERE project_id=? ORDER BY state, github_number",
                    (project_id,),
                ).fetchall()
            return [self._row_to_issue(r) for r in rows]
        finally:
            conn.close()

    def get_roadmap_issue_by_number(self, project_id: int, issue_number: int) -> Optional[RoadmapIssue]:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM roadmap_issues WHERE project_id=? AND github_number=?",
                (project_id, issue_number),
            ).fetchone()
            return self._row_to_issue(row) if row else None
        finally:
            conn.close()

    def get_filter_options(self, project_id: int) -> dict:
        conn = get_connection()
        try:
            milestones = conn.execute(
                "SELECT DISTINCT milestone_title FROM roadmap_issues WHERE project_id=? AND milestone_title != ''",
                (project_id,),
            ).fetchall()
            return {
                "milestones": [r["milestone_title"] for r in milestones],
            }
        finally:
            conn.close()

    @staticmethod
    def _row_to_milestone(r) -> Milestone:
        return Milestone(
            id=r["id"], project_id=r["project_id"],
            github_number=r["github_number"], title=r["title"],
            description=r["description"], state=r["state"],
            open_issues=r["open_issues"], closed_issues=r["closed_issues"],
            due_on=r["due_on"], html_url=r["html_url"],
            created_at=r["created_at"] if "created_at" in r.keys() else "",
            updated_at=r["updated_at"] if "updated_at" in r.keys() else "",
            snapshot_at=r["snapshot_at"],
        )

    @staticmethod
    def _row_to_issue(r) -> RoadmapIssue:
        keys = r.keys()
        return RoadmapIssue(
            id=r["id"], project_id=r["project_id"],
            github_number=r["github_number"], title=r["title"],
            body=r["body"] if "body" in keys else "",
            state=r["state"],
            author=r["author"] if "author" in keys else "",
            assignees=r["assignees"] if "assignees" in keys else "",
            labels=r["labels"],
            milestone_number=r["milestone_number"],
            milestone_title=r["milestone_title"],
            comments_count=r["comments_count"] if "comments_count" in keys else 0,
            html_url=r["html_url"],
            created_at=r["created_at"], updated_at=r["updated_at"],
            closed_at=r["closed_at"] if "closed_at" in keys else "",
            snapshot_at=r["snapshot_at"],
        )
