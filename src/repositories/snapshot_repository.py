from datetime import datetime
from typing import Optional
from src.models.repo_snapshot import RepoSnapshot
from src.models.branch_snapshot import BranchSnapshot
from src.models.local_git_snapshot import LocalGitSnapshot
from src.repositories.database import get_connection


class SnapshotRepository:
    def save_repo_snapshot(self, snap: RepoSnapshot) -> RepoSnapshot:
        conn = get_connection()
        try:
            now = datetime.now().isoformat()
            cursor = conn.execute(
                """INSERT INTO repo_snapshots
                   (project_id, default_branch, open_pr_count, open_issue_count,
                    latest_action_status, latest_action_conclusion,
                    latest_action_name, latest_action_url,
                    latest_action_branch, latest_action_run_at,
                    has_readme, has_mvp_md, has_mvc_md, has_best_practices_md,
                    phase, git_work_state, next_action, snapshot_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (snap.project_id, snap.default_branch,
                 snap.open_pr_count, snap.open_issue_count,
                 snap.latest_action_status, snap.latest_action_conclusion,
                 snap.latest_action_name, snap.latest_action_url,
                 snap.latest_action_branch, snap.latest_action_run_at,
                 snap.has_readme, snap.has_mvp_md,
                 snap.has_mvc_md, snap.has_best_practices_md,
                 snap.phase, snap.git_work_state, snap.next_action, now),
            )
            conn.commit()
            snap.id = cursor.lastrowid
            snap.snapshot_at = now
            return snap
        finally:
            conn.close()

    def get_latest_repo_snapshot(self, project_id: int) -> Optional[RepoSnapshot]:
        conn = get_connection()
        try:
            row = conn.execute(
                """SELECT * FROM repo_snapshots
                   WHERE project_id=? ORDER BY snapshot_at DESC LIMIT 1""",
                (project_id,),
            ).fetchone()
            if row is None:
                return None
            return RepoSnapshot(
                id=row["id"], project_id=row["project_id"],
                default_branch=row["default_branch"],
                open_pr_count=row["open_pr_count"],
                open_issue_count=row["open_issue_count"],
                latest_action_status=row["latest_action_status"],
                latest_action_conclusion=row["latest_action_conclusion"],
                latest_action_name=row["latest_action_name"],
                latest_action_url=row["latest_action_url"],
                latest_action_branch=row["latest_action_branch"],
                latest_action_run_at=row["latest_action_run_at"],
                has_readme=bool(row["has_readme"]),
                has_mvp_md=bool(row["has_mvp_md"]),
                has_mvc_md=bool(row["has_mvc_md"]),
                has_best_practices_md=bool(row["has_best_practices_md"]),
                phase=row["phase"], git_work_state=row["git_work_state"],
                next_action=row["next_action"],
                snapshot_at=row["snapshot_at"],
            )
        finally:
            conn.close()

    def replace_branch_snapshots(self, project_id: int, snapshots: list[BranchSnapshot]) -> None:
        conn = get_connection()
        try:
            conn.execute("BEGIN")
            conn.execute("DELETE FROM branch_snapshots WHERE project_id=?", (project_id,))
            now = datetime.now().isoformat()
            for s in snapshots:
                conn.execute(
                    """INSERT INTO branch_snapshots
                       (project_id, branch_name, is_default, is_protected,
                        latest_commit_sha, latest_commit_message, updated_at,
                        has_open_pr, category, recommended_action, snapshot_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (s.project_id, s.branch_name, s.is_default, s.is_protected,
                     s.latest_commit_sha, s.latest_commit_message, s.updated_at,
                     s.has_open_pr, s.category, s.recommended_action, now),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def save_branch_snapshots(self, snapshots: list[BranchSnapshot]) -> None:
        if not snapshots:
            return
        self.replace_branch_snapshots(snapshots[0].project_id, snapshots)

    def get_branch_snapshots(self, project_id: int) -> list[BranchSnapshot]:
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT * FROM branch_snapshots WHERE project_id=? ORDER BY branch_name",
                (project_id,),
            ).fetchall()
            return [
                BranchSnapshot(
                    id=r["id"], project_id=r["project_id"],
                    branch_name=r["branch_name"],
                    is_default=bool(r["is_default"]),
                    is_protected=bool(r["is_protected"]),
                    latest_commit_sha=r["latest_commit_sha"],
                    latest_commit_message=r["latest_commit_message"],
                    updated_at=r["updated_at"],
                    has_open_pr=bool(r["has_open_pr"]),
                    category=r["category"],
                    recommended_action=r["recommended_action"],
                    snapshot_at=r["snapshot_at"],
                )
                for r in rows
            ]
        finally:
            conn.close()

    def save_local_git_snapshot(self, snap: LocalGitSnapshot) -> LocalGitSnapshot:
        conn = get_connection()
        try:
            now = datetime.now().isoformat()
            cursor = conn.execute(
                """INSERT INTO local_git_snapshots
                   (project_id, path_exists, is_git_repo, current_branch,
                    has_uncommitted_changes, uncommitted_details,
                    unpushed_count, unpulled_count,
                    latest_commit_hash, latest_commit_message,
                    latest_commit_author, latest_commit_date, snapshot_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (snap.project_id, snap.path_exists, snap.is_git_repo,
                 snap.current_branch, snap.has_uncommitted_changes,
                 snap.uncommitted_details, snap.unpushed_count,
                 snap.unpulled_count, snap.latest_commit_hash,
                 snap.latest_commit_message, snap.latest_commit_author,
                 snap.latest_commit_date, now),
            )
            conn.commit()
            snap.id = cursor.lastrowid
            snap.snapshot_at = now
            return snap
        finally:
            conn.close()

    def get_latest_local_snapshot(self, project_id: int) -> Optional[LocalGitSnapshot]:
        conn = get_connection()
        try:
            row = conn.execute(
                """SELECT * FROM local_git_snapshots
                   WHERE project_id=? ORDER BY snapshot_at DESC LIMIT 1""",
                (project_id,),
            ).fetchone()
            if row is None:
                return None
            return LocalGitSnapshot(
                id=row["id"], project_id=row["project_id"],
                path_exists=bool(row["path_exists"]),
                is_git_repo=bool(row["is_git_repo"]),
                current_branch=row["current_branch"],
                has_uncommitted_changes=bool(row["has_uncommitted_changes"]),
                uncommitted_details=row["uncommitted_details"],
                unpushed_count=row["unpushed_count"],
                unpulled_count=row["unpulled_count"],
                latest_commit_hash=row["latest_commit_hash"],
                latest_commit_message=row["latest_commit_message"],
                latest_commit_author=row["latest_commit_author"],
                latest_commit_date=row["latest_commit_date"],
                snapshot_at=row["snapshot_at"],
            )
        finally:
            conn.close()

    def save_prompt(self, project_id: int, prompt_type: str, prompt_text: str) -> None:
        conn = get_connection()
        try:
            now = datetime.now().isoformat()
            conn.execute(
                """INSERT INTO generated_prompts
                   (project_id, prompt_type, prompt_text, generated_at)
                   VALUES (?,?,?,?)""",
                (project_id, prompt_type, prompt_text, now),
            )
            conn.commit()
        finally:
            conn.close()
