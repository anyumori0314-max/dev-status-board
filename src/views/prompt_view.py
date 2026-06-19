import streamlit as st
from src.controllers.project_controller import ProjectController
from src.controllers.prompt_controller import PromptController


def render_prompt_view():
    st.header("AI用プロンプト生成")

    project_ctrl = ProjectController()
    projects = project_ctrl.get_tracking_projects()

    if not projects:
        st.info("管理対象プロジェクトがありません。")
        return

    project_names = [f"{p.github_repo} ({p.github_owner})" for p in projects]
    selected_idx = st.selectbox("プロジェクトを選択", range(len(projects)),
                                format_func=lambda i: project_names[i],
                                key="prompt_project")
    project = projects[selected_idx]

    if st.button("プロンプトを生成"):
        prompt_ctrl = PromptController()
        with st.spinner("プロンプト生成中..."):
            prompts = prompt_ctrl.generate_all_prompts(project)
            st.session_state[f"prompts_{project.id}"] = prompts
        st.success("プロンプト生成完了")

    prompts = st.session_state.get(f"prompts_{project.id}")
    if not prompts:
        st.info("「プロンプトを生成」ボタンを押してください。")
        return

    st.subheader("Claude Code向け - 実装・修正プロンプト")
    st.text_area(
        "Claude Codeプロンプト",
        value=prompts["claude_code"],
        height=300,
        key=f"claude_prompt_{project.id}",
    )

    st.subheader("Codex向け - 動作確認・テストプロンプト")
    st.text_area(
        "Codex テストプロンプト",
        value=prompts["codex_test"],
        height=250,
        key=f"codex_test_{project.id}",
    )

    st.subheader("Codex向け - ベストプラクティス確認プロンプト")
    st.text_area(
        "Codex ベストプラクティスプロンプト",
        value=prompts["codex_best_practices"],
        height=250,
        key=f"codex_bp_{project.id}",
    )
