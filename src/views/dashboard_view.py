import streamlit as st

from src.controllers.project_controller import ProjectController
from src.controllers.sync_controller import SyncController


def render_dashboard():
    st.header("Dashboard")
    controller = ProjectController()
    projects = controller.get_tracking_projects()
    if not projects:
        st.info("管理対象プロジェクトがありません")
        return
    if st.button("全プロジェクトを同期", key="dashboard_sync"):
        sync = SyncController()
        for project in projects:
            result = sync.sync_project(project)
            if result["status"] == "partial_success":
                st.warning(f"{project.github_repo}: 部分成功。失敗項目は既存値を保持しました")
            elif result["status"] == "failure":
                st.error(f"{project.github_repo}: 同期失敗。既存値を保持しました")
        st.rerun()
    for project in projects:
        status = controller.get_project_status(project.id)
        repo = status["repo_snapshot"]
        local = status["local_snapshot"]
        with st.container(border=True):
            st.subheader(project.github_repo)
            st.markdown(f"**開発フェーズ:** `{project.project_phase}`")
            st.markdown(f"**Git作業状態:** `{repo.git_work_state if repo else 'unknown'}`")
            cols = st.columns(3)
            cols[0].metric("Open PR", repo.open_pr_count if repo else 0)
            cols[1].metric("Open Issues", repo.open_issue_count if repo else 0)
            cols[2].metric("Actions", repo.latest_action_conclusion if repo and repo.latest_action_conclusion else "なし")
            if local and local.has_uncommitted_changes:
                st.warning("未コミット変更があります")


def _render_warnings(repo_snap, local_snap, project):
    return None
