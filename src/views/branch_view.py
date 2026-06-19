import streamlit as st

from src.controllers.project_controller import ProjectController
from src.controllers.sync_controller import SyncController


def render_branch_view():
    st.header("ブランチ管理")
    controller = ProjectController()
    projects = controller.get_tracking_projects()
    if not projects:
        st.info("管理対象プロジェクトがありません")
        return
    index = st.selectbox("プロジェクト", range(len(projects)), format_func=lambda i: projects[i].github_repo, key="branch_project")
    project = projects[index]
    if st.button("ブランチ情報を更新"):
        result = SyncController().sync_project(project)
        if result["status"] == "failure":
            st.error("同期失敗。既存ブランチ情報を保持しました")
        else:
            st.rerun()
    for branch in controller.get_project_status(project.id)["branches"]:
        with st.container(border=True):
            st.markdown(f"**{branch.branch_name}**")
            st.caption(f"分類: {branch.category} / Open PR: {'あり' if branch.has_open_pr else 'なし'}")
    st.subheader("Pull Requests")
    try:
        prs = controller.get_pull_requests(project)
    except Exception as exc:
        st.error(f"PR取得エラー: {exc}")
        return
    for pr in prs[:20]:
        st.markdown(f"- {pr.get('title', '')} ({'merged' if pr.get('merged_at') else pr.get('state', '')})")
