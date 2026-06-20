import streamlit as st

from src.controllers.project_controller import ProjectController
from src.controllers.roadmap_controller import RoadmapController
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
    roadmap_ctrl = RoadmapController()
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
            _render_roadmap_summary(roadmap_ctrl, project.id)


def _render_roadmap_summary(roadmap_ctrl, project_id):
    try:
        data = roadmap_ctrl.get_dashboard_roadmap_summary(project_id)
    except Exception:
        return

    if not data.get("has_data"):
        st.caption("ロードマップ: 未同期")
        return

    cols = st.columns(5)
    cols[0].metric("Roadmap Open", data["open_issue_count"])
    current = data.get("current_issue")
    if current:
        cols[1].caption(f"作業中: #{current.issue.github_number} {current.issue.title}")
    else:
        cols[1].caption("作業中: なし")
    cols[2].metric("ブロッカー", data["blocker_count"])
    next_issue = data.get("next_issue")
    if next_issue:
        cols[3].caption(f"次: #{next_issue.issue.github_number} {next_issue.issue.title}")
    else:
        cols[3].caption("次: なし")
    cols[4].metric("MS進捗", f"{data['current_milestone_progress']:.0%}")


def _render_warnings(repo_snap, local_snap, project):
    return None
