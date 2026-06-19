from src.models.project import Project
from src.models.repo_snapshot import RepoSnapshot
from src.models.local_git_snapshot import LocalGitSnapshot
from src.services.phase_detector import PhaseDetector


class PromptGenerator:
    def __init__(self):
        self.phase_detector = PhaseDetector()

    def generate_claude_code_prompt(
        self,
        project: Project,
        phase: str,
        next_action: str,
        repo_snapshot: RepoSnapshot | None = None,
        local_snapshot: LocalGitSnapshot | None = None,
    ) -> str:
        lines = [
            f"# {project.github_repo} - Claude Code作業依頼",
            "",
            f"## プロジェクト情報",
            f"- リポジトリ: {project.github_owner}/{project.github_repo}",
            f"- 現在位置: {self.phase_detector.get_label(phase)}",
        ]

        if local_snapshot and local_snapshot.is_git_repo:
            lines.append(f"- 現在ブランチ: {local_snapshot.current_branch}")
            lines.append(f"- 最新コミット: {local_snapshot.latest_commit_message}")
            if local_snapshot.has_uncommitted_changes:
                lines.append(f"- 未コミット変更: あり")
            if local_snapshot.unpushed_count > 0:
                lines.append(f"- 未pushコミット: {local_snapshot.unpushed_count}件")

        if repo_snapshot:
            if repo_snapshot.open_pr_count > 0:
                lines.append(f"- open PR: {repo_snapshot.open_pr_count}件")
            if repo_snapshot.latest_action_conclusion:
                lines.append(f"- Actions: {repo_snapshot.latest_action_conclusion}")

        lines.extend([
            "",
            f"## 依頼内容",
            f"{next_action}",
            "",
            "## 注意事項",
            "- 既存のコードスタイルに合わせてください",
            "- テストも合わせて更新してください",
            "- 破壊的変更がある場合は事前に報告してください",
        ])

        return "\n".join(lines)

    def generate_codex_test_prompt(
        self,
        project: Project,
        phase: str,
        next_action: str,
        repo_snapshot: RepoSnapshot | None = None,
        local_snapshot: LocalGitSnapshot | None = None,
    ) -> str:
        lines = [
            f"# {project.github_repo} - Codex動作確認・テスト依頼",
            "",
            f"## プロジェクト情報",
            f"- リポジトリ: {project.github_owner}/{project.github_repo}",
            f"- 現在位置: {self.phase_detector.get_label(phase)}",
        ]

        if local_snapshot and local_snapshot.is_git_repo:
            lines.append(f"- 現在ブランチ: {local_snapshot.current_branch}")

        if repo_snapshot:
            if repo_snapshot.latest_action_conclusion:
                lines.append(f"- Actions: {repo_snapshot.latest_action_conclusion}")

        lines.extend([
            "",
            "## 依頼内容",
            "以下の観点で動作確認・テストを実施してください:",
            "",
            f"1. 現在の状態: {self.phase_detector.get_label(phase)}",
            f"2. 次の作業: {next_action}",
            "3. 既存テストの実行と結果確認",
            "4. エッジケースの確認",
            "5. パフォーマンスの問題がないか確認",
        ])

        return "\n".join(lines)

    def generate_codex_best_practices_prompt(
        self,
        project: Project,
        phase: str,
        repo_snapshot: RepoSnapshot | None = None,
    ) -> str:
        lines = [
            f"# {project.github_repo} - ベストプラクティス確認依頼",
            "",
            f"## プロジェクト情報",
            f"- リポジトリ: {project.github_owner}/{project.github_repo}",
            f"- 現在位置: {self.phase_detector.get_label(phase)}",
            "",
            "## 確認項目",
            "以下の観点でコードベースを確認してください:",
            "",
            "1. コード品質とリーダビリティ",
            "2. セキュリティ（APIキーの管理、入力バリデーション）",
            "3. エラーハンドリング",
            "4. テストカバレッジ",
            "5. ドキュメントの整備状況",
            "6. 依存パッケージのバージョン管理",
            "7. CI/CDパイプラインの設定",
        ]

        if repo_snapshot:
            missing = []
            if not repo_snapshot.has_readme:
                missing.append("README.md")
            if not repo_snapshot.has_mvp_md:
                missing.append("docs/MVP.md")
            if not repo_snapshot.has_mvc_md:
                missing.append("docs/MVC.md")
            if not repo_snapshot.has_best_practices_md:
                missing.append("docs/BEST_PRACTICES.md")
            if missing:
                lines.append("")
                lines.append(f"## 不足ドキュメント")
                for m in missing:
                    lines.append(f"- {m}")

        return "\n".join(lines)
