import streamlit as st

from src.controllers.project_controller import ProjectController
from src.controllers.sync_controller import SyncController
from src.models.project import PROJECT_PHASES


def render_project_detail():
    st.header("プロジェクト詳細")
    controller = ProjectController()
    projects = controller.get_all_projects()
    if not projects:
        st.info("プロジェクトがありません")
        return
    index = st.selectbox("プロジェクト", range(len(projects)), format_func=lambda i: projects[i].github_repo)
    project = projects[index]
    if st.button("このプロジェクトを同期"):
        result = SyncController().sync_project(project)
        {"success": st.success, "partial_success": st.warning, "failure": st.error}[result["status"]](f"同期結果: {result['status']}")
    phase = st.selectbox("開発フェーズ", PROJECT_PHASES, index=PROJECT_PHASES.index(project.project_phase), key=f"phase_{project.id}")
    if phase != project.project_phase and st.button("フェーズを保存", key=f"save_phase_{project.id}"):
        controller.update_project_phase(project.id, phase)
        st.rerun()
    editor_options = ["cursor", "vscode"]
    editor_labels = {"cursor": "Cursor", "vscode": "Visual Studio Code"}
    current_editor_index = editor_options.index(project.preferred_editor) if project.preferred_editor in editor_options else 0
    editor = st.selectbox("推奨エディタ", editor_options, index=current_editor_index, format_func=lambda e: editor_labels[e], key=f"editor_{project.id}")
    if editor != project.preferred_editor and st.button("エディタを保存", key=f"save_editor_{project.id}"):
        controller.update_preferred_editor(project.id, editor)
        st.rerun()
    path = st.text_input("ローカルパス", project.local_path, key=f"path_{project.id}")
    if path != project.local_path and st.button("パスを保存", key=f"save_path_{project.id}"):
        controller.update_local_path(project.id, path)
        st.rerun()
    status = controller.get_project_status(project.id)
    repo = status["repo_snapshot"]
    if repo:
        st.markdown(f"**Git作業状態:** `{repo.git_work_state}`")
        st.metric("Open Issues", repo.open_issue_count)
