from src.models.repo_snapshot import RepoSnapshot
from src.models.local_git_snapshot import LocalGitSnapshot


PHASE_LABELS = {
    "actions_failed": "CI失敗 - 修正が必要",
    "uncommitted_changes": "作業中 - 未コミット変更あり",
    "unpushed_commits": "push待ち",
    "open_pr": "レビュー中 - PR open",
    "feature_branch": "実装中",
    "mvc_designed": "MVC設計済み",
    "mvp_spec": "MVP仕様書作成済み",
    "readme_exists": "初期構成",
    "no_readme": "初期準備不足",
    "released": "リリース済み",
    "merged_pr": "main反映済み",
}


class PhaseDetector:
    def detect(
        self,
        repo_snapshot: RepoSnapshot | None = None,
        local_snapshot: LocalGitSnapshot | None = None,
        branches: list | None = None,
        pull_requests: list | None = None,
    ) -> str:
        if repo_snapshot and repo_snapshot.latest_action_conclusion == "failure":
            return "actions_failed"

        if local_snapshot and local_snapshot.has_uncommitted_changes:
            return "uncommitted_changes"

        if local_snapshot and local_snapshot.unpushed_count > 0:
            return "unpushed_commits"

        has_open_pr = False
        has_merged_pr = False
        if pull_requests:
            for pr in pull_requests:
                state = pr.get("state", "")
                merged = pr.get("merged_at") is not None
                if state == "open":
                    has_open_pr = True
                if merged:
                    has_merged_pr = True
        if repo_snapshot and repo_snapshot.open_pr_count > 0:
            has_open_pr = True

        if has_open_pr:
            return "open_pr"

        has_feature = False
        if branches:
            for b in branches:
                name = b if isinstance(b, str) else b.get("name", "")
                if name.startswith("feature/"):
                    has_feature = True
                    break

        if has_feature:
            return "feature_branch"

        if repo_snapshot:
            if repo_snapshot.has_mvc_md:
                return "mvc_designed"
            if repo_snapshot.has_mvp_md:
                return "mvp_spec"
            if repo_snapshot.has_readme:
                return "readme_exists"

        return "no_readme"

    def get_label(self, phase: str) -> str:
        return PHASE_LABELS.get(phase, phase)
