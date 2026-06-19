from dataclasses import dataclass

import streamlit as st

from src.controllers.launcher_controller import LauncherController
from src.controllers.project_controller import ProjectController
from src.models.launch_action import LaunchAction

EDITOR_LABELS = {
    "cursor": "Cursor",
    "vscode": "Visual Studio Code",
}


@dataclass
class ButtonState:
    disabled: bool
    reasons: list[str]


def compute_button_states(status: dict[str, LaunchAction]) -> dict[str, ButtonState]:
    path_ok = status["path_valid"].is_available
    return {
        "cursor": ButtonState(
            disabled=not (status["cursor"].is_available and path_ok),
            reasons=collect_disabled_reasons(status["path_valid"], status["cursor"]),
        ),
        "vscode": ButtonState(
            disabled=not (status["vscode"].is_available and path_ok),
            reasons=collect_disabled_reasons(status["path_valid"], status["vscode"]),
        ),
        "powershell": ButtonState(
            disabled=not (status["powershell"].is_available and path_ok),
            reasons=collect_disabled_reasons(status["path_valid"], status["powershell"]),
        ),
    }


def collect_disabled_reasons(*actions: LaunchAction) -> list[str]:
    return [a.warning_message for a in actions if a.warning_message]


def render_launch_view():
    st.header("開発開始")
    project_controller = ProjectController()
    projects = project_controller.get_tracking_projects()
    if not projects:
        st.info("管理対象プロジェクトがありません")
        return
    index = st.selectbox("プロジェクト", range(len(projects)), format_func=lambda i: projects[i].github_repo, key="launch_project")
    project = projects[index]
    launcher = LauncherController()
    status = launcher.get_launch_status(project)
    st.markdown(f"**プロジェクト:** {project.github_repo}")

    editor_label = EDITOR_LABELS.get(project.preferred_editor, project.preferred_editor)
    st.markdown(f"**推奨エディタ:** {editor_label}")

    buttons = compute_button_states(status)

    if st.button("Cursorで開く", disabled=buttons["cursor"].disabled):
        result = launcher.open_cursor(project)
        if result.is_available:
            st.success("Cursorを起動しました")
        else:
            st.error(result.warning_message)

    if buttons["cursor"].disabled:
        for reason in buttons["cursor"].reasons:
            st.caption(reason)

    if st.button("VS Codeで開く", disabled=buttons["vscode"].disabled):
        result = launcher.open_vscode(project)
        if result.is_available:
            st.success("VS Codeを起動しました")
        else:
            st.error(result.warning_message)

    if buttons["vscode"].disabled:
        for reason in buttons["vscode"].reasons:
            st.caption(reason)

    if st.button("PowerShellで開く", disabled=buttons["powershell"].disabled):
        result = launcher.open_powershell(project)
        if result.is_available:
            st.success("PowerShellを起動しました")
        else:
            st.error(result.warning_message)

    if buttons["powershell"].disabled:
        for reason in buttons["powershell"].reasons:
            st.caption(reason)

    if st.button("GitHubで開く"):
        result = launcher.open_github(project)
        if not result.is_available:
            st.error(result.warning_message)
