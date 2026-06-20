import streamlit as st

from src.config.settings import GITHUB_OWNER
from src.controllers.project_controller import ProjectController
from src.controllers.sync_controller import SyncController
from src.repositories.database import init_db
from src.views.branch_view import render_branch_view
from src.views.dashboard_view import render_dashboard
from src.views.launch_view import render_launch_view
from src.views.project_detail_view import render_project_detail
from src.views.prompt_view import render_prompt_view
from src.views.roadmap_view import render_roadmap_view


def initialize_app() -> None:
    init_db()


def render_github_sync() -> None:
    st.header("GitHub同期・リポジトリ追加")
    controller = ProjectController()
    owner = st.text_input("GitHub Owner", value=GITHUB_OWNER)
    if st.button("リポジトリ一覧を取得"):
        try:
            st.session_state["github_repos"] = controller.fetch_github_repos(owner)
            st.session_state["github_owner"] = owner
            st.success("リポジトリ一覧を取得しました")
        except Exception as exc:
            st.error(f"取得エラー: {exc}")
    for repo in st.session_state.get("github_repos", []):
        name = repo.get("name", "")
        with st.container(border=True):
            st.markdown(f"**{name}**")
            st.caption(repo.get("description") or "")
            if controller.is_registered(owner, name):
                st.success("登録済み")
            elif st.button("追加", key=f"add_{name}"):
                controller.register_project(owner, name, repo.get("html_url", ""), repo.get("description") or "", repo.get("default_branch", "main"))
                st.rerun()
    projects = controller.get_tracking_projects()
    if projects and st.button("全プロジェクトを同期"):
        sync = SyncController()
        for project in projects:
            result = sync.sync_project(project)
            if result["status"] == "success":
                st.success(f"{project.github_repo}: 同期成功")
            elif result["status"] == "partial_success":
                st.warning(f"{project.github_repo}: 部分成功（既存値を保持）")
            else:
                st.error(f"{project.github_repo}: 同期失敗")


def main() -> None:
    initialize_app()
    st.set_page_config(page_title="Dev Status Board", page_icon="📊", layout="wide")
    st.title("Dev Status Board")
    pages = {
        "Dashboard": render_dashboard,
        "GitHub同期・リポジトリ追加": render_github_sync,
        "プロジェクト詳細": render_project_detail,
        "ブランチ管理": render_branch_view,
        "プロンプト生成": render_prompt_view,
        "開発ロードマップ": render_roadmap_view,
        "開発開始": render_launch_view,
    }
    page = st.sidebar.radio("メニュー", list(pages))
    pages[page]()


if __name__ == "__main__":
    main()
