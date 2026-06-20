import json

import streamlit as st

from src.controllers.project_controller import ProjectController
from src.controllers.roadmap_controller import RoadmapController


def render_roadmap_view():
    st.header("開発ロードマップ")
    project_ctrl = ProjectController()
    projects = project_ctrl.get_tracking_projects()
    if not projects:
        st.info("管理対象プロジェクトがありません")
        return
    index = st.selectbox(
        "プロジェクト",
        range(len(projects)),
        format_func=lambda i: projects[i].github_repo,
        key="roadmap_project",
    )
    project = projects[index]
    roadmap_ctrl = RoadmapController()

    sync_result = None
    if st.button("Issue・Milestoneを同期", key="roadmap_sync"):
        try:
            sync_result = roadmap_ctrl.sync_roadmap(project)
            if sync_result["status"] == "success":
                st.success("ロードマップを同期しました")
            elif sync_result["status"] == "partial_success":
                st.warning("部分的に同期しました。失敗項目は既存値を保持しました")
            else:
                st.error("ロードマップの同期に失敗しました")
        except Exception as exc:
            st.error(f"同期エラー: {exc}")

    summary = roadmap_ctrl.get_roadmap_summary(project.id, sync_result)

    _render_sync_info(summary)
    _render_summary_metrics(summary)
    _render_current_work(summary)
    _render_next_task(summary)
    _render_blockers(summary)
    _render_milestones(summary)
    _render_issue_list(roadmap_ctrl, project)
    _render_issue_detail(roadmap_ctrl, project)


def _render_sync_info(summary):
    with st.container(border=True):
        st.subheader("同期情報")
        cols = st.columns(4)
        cols[0].metric("取得Issue数", summary.fetched_issue_count)
        cols[1].metric("取得Milestone数", summary.fetched_milestone_count)
        cols[2].caption(f"最終同期: {summary.last_synced_at[:19] if summary.last_synced_at else '未同期'}")
        cols[3].caption(f"同期結果: {summary.sync_status or '---'}")
        if summary.sanitized_errors:
            for err in summary.sanitized_errors:
                st.warning(err)


def _render_summary_metrics(summary):
    st.subheader("概要")
    cols = st.columns(6)
    cols[0].metric("Open Issues", summary.open_issue_count)
    cols[1].metric("Closed Issues", summary.closed_issue_count)
    cols[2].metric("作業中", summary.in_progress_count)
    cols[3].metric("ブロッカー", summary.blocker_count)
    cols[4].metric("High Priority", summary.high_priority_count)
    cols[5].metric("Milestones", summary.milestone_count)


def _render_current_work(summary):
    st.subheader("現在作業中")
    if not summary.current_issue:
        st.info("現在作業中のIssueはありません")
        return
    st.caption(f"作業中Issue数: {summary.in_progress_count}")
    d = summary.current_issue
    with st.container(border=True):
        st.markdown(f"**#{d.issue.github_number}** {d.issue.title}")
        cols = st.columns(4)
        cols[0].caption(f"優先度: {d.parsed_labels.priority or 'なし'}")
        cols[1].caption(f"Milestone: {d.milestone_title or 'なし'}")
        cols[2].caption(f"更新日時: {d.issue.updated_at[:10] if d.issue.updated_at else '---'}")
        if d.safe_url:
            cols[3].markdown(f"[GitHub]({d.safe_url})")
        else:
            cols[3].caption("無効なURL")


def _render_next_task(summary):
    st.subheader("次の推奨タスク")
    if not summary.next_issue:
        st.info("推奨タスクはありません")
        return
    d = summary.next_issue
    with st.container(border=True):
        st.markdown(f"**#{d.issue.github_number}** {d.issue.title}")
        cols = st.columns(4)
        cols[0].caption(f"優先度: {d.parsed_labels.priority or 'なし'}")
        cols[1].caption(f"Milestone: {d.milestone_title or 'なし'}")
        if d.safe_url:
            cols[2].markdown(f"[GitHub]({d.safe_url})")
        else:
            cols[2].caption("無効なURL")
        if d.recommendation_reason:
            st.text(d.recommendation_reason)


def _render_blockers(summary):
    st.subheader("ブロッカー")
    if not summary.blockers:
        st.info("ブロッカーはありません")
        return
    for d in summary.blockers:
        with st.container(border=True):
            st.markdown(f"**#{d.issue.github_number}** {d.issue.title}")
            cols = st.columns(5)
            cols[0].caption(f"優先度: {d.parsed_labels.priority or 'なし'}")
            cols[1].caption(f"Milestone: {d.milestone_title or 'なし'}")
            cols[2].caption(f"更新日時: {d.issue.updated_at[:10] if d.issue.updated_at else '---'}")
            if d.safe_url:
                cols[3].markdown(f"[GitHub]({d.safe_url})")
            else:
                cols[3].caption("無効なURL")


def _render_milestones(summary):
    st.subheader("Milestone一覧")
    if not summary.milestone_progress:
        st.info("Milestoneがありません")
        return
    for md in summary.milestone_progress:
        m = md.milestone
        with st.container(border=True):
            state_icon = "✅" if m.state == "closed" else "\U0001f4cb"
            st.markdown(f"{state_icon} **{m.title}**")
            st.progress(md.progress, text=f"{m.closed_issues}/{m.open_issues + m.closed_issues} issues ({md.progress:.0%})")
            cols = st.columns(4)
            cols[0].caption(f"状態: {m.state}")
            cols[1].caption(f"Open: {m.open_issues} / Closed: {m.closed_issues}")
            cols[2].caption(f"期限: {m.due_on[:10] if m.due_on else 'なし'}")
            if md.safe_url:
                cols[3].markdown(f"[GitHub]({md.safe_url})")
            else:
                cols[3].caption("無効なURL")


def _render_issue_list(roadmap_ctrl, project):
    st.subheader("Issue一覧")

    col1, col2, col3, col4, col5, col6 = st.columns(6)
    with col1:
        state_filter = st.selectbox("状態", ["すべて", "open", "closed"], key="ri_state")
    with col2:
        ms_filter = st.text_input("Milestone", key="ri_ms")
    with col3:
        status_filter = st.selectbox("状態ラベル", ["すべて", "todo", "in-progress", "blocked"], key="ri_status")
    with col4:
        priority_filter = st.selectbox("優先度", ["すべて", "high", "medium", "low"], key="ri_prio")
    with col5:
        type_filter = st.selectbox("種類", ["すべて", "feature", "fix", "docs", "test"], key="ri_type")
    with col6:
        keyword_filter = st.text_input("キーワード", key="ri_kw")

    filtered = roadmap_ctrl.get_filtered_issues(
        project.id,
        state=state_filter if state_filter != "すべて" else "",
        milestone_title=ms_filter or "",
        status_label=status_filter if status_filter != "すべて" else "",
        priority=priority_filter if priority_filter != "すべて" else "",
        issue_type=type_filter if type_filter != "すべて" else "",
        keyword=keyword_filter or "",
    )

    if not filtered:
        st.info("該当するIssueがありません")
        return

    for d in filtered:
        assignees = ", ".join(f"@{a}" for a in d.assignee_list) if d.assignee_list else ""
        cols = st.columns([1, 4, 1, 1, 1, 1, 2, 2, 2, 1])
        cols[0].caption(f"#{d.issue.github_number}")
        cols[1].caption(d.issue.title)
        cols[2].caption(d.issue.state)
        cols[3].caption(d.parsed_labels.priority or "-")
        cols[4].caption(d.parsed_labels.status_label or "-")
        cols[5].caption(d.parsed_labels.issue_type or "-")
        cols[6].caption(d.milestone_title or "-")
        cols[7].caption(assignees or "-")
        cols[8].caption(d.issue.updated_at[:10] if d.issue.updated_at else "-")
        if d.safe_url:
            cols[9].markdown(f"[Link]({d.safe_url})")
        else:
            cols[9].caption("-")


def _render_issue_detail(roadmap_ctrl, project):
    st.subheader("Issue詳細")
    issue_number = st.number_input("Issue番号を入力", min_value=1, step=1, key="ri_detail_num")
    if not st.button("詳細を表示", key="ri_detail_btn"):
        return

    detail = roadmap_ctrl.get_issue_detail(project.id, int(issue_number))
    if not detail:
        st.info("該当するIssueが見つかりません")
        return

    issue = detail.issue
    with st.container(border=True):
        st.markdown(f"### #{issue.github_number} {issue.title}")
        cols = st.columns(2)
        cols[0].markdown(f"**状態:** {issue.state}")
        cols[0].markdown(f"**作成者:** {issue.author or '不明'}")
        assignees = ", ".join(f"@{a}" for a in detail.assignee_list)
        cols[0].markdown(f"**担当者:** {assignees or 'なし'}")
        cols[0].markdown(f"**Milestone:** {issue.milestone_title or 'なし'}")
        cols[0].markdown(f"**コメント数:** {issue.comments_count}")
        cols[1].markdown(f"**作成日時:** {issue.created_at or '---'}")
        cols[1].markdown(f"**更新日時:** {issue.updated_at or '---'}")
        cols[1].markdown(f"**Close日時:** {issue.closed_at or '---'}")
        if detail.safe_url:
            cols[1].markdown(f"[GitHubで開く]({detail.safe_url})")
        else:
            cols[1].caption("無効なURL")

        if detail.label_list:
            st.markdown("**ラベル:** " + " ".join(f"`{l}`" for l in detail.label_list))

        if issue.body:
            st.markdown("---")
            st.markdown("**本文:**")
            st.text(issue.body)

    _render_prompt_generation(roadmap_ctrl, project, int(issue_number))


def _render_prompt_generation(roadmap_ctrl, project, issue_number):
    st.subheader("プロンプト生成")

    branch_name = roadmap_ctrl.get_branch_name(project.id, issue_number)
    if branch_name:
        switch_cmd = roadmap_ctrl.get_git_switch_command(project.id, issue_number)
        st.markdown("**推奨ブランチ名:**")
        st.code(branch_name)
        st.markdown("**推奨コマンド:**")
        st.code(switch_cmd)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Claude Code用プロンプト生成", key=f"claude_prompt_{issue_number}"):
            prompt = roadmap_ctrl.generate_issue_claude_prompt(project, issue_number)
            if prompt:
                st.session_state[f"claude_issue_prompt_{issue_number}"] = prompt
            else:
                st.warning("プロンプト生成に失敗しました")
    with col2:
        if st.button("Codex用プロンプト生成", key=f"codex_prompt_{issue_number}"):
            prompt = roadmap_ctrl.generate_issue_codex_prompt(project, issue_number)
            if prompt:
                st.session_state[f"codex_issue_prompt_{issue_number}"] = prompt
            else:
                st.warning("プロンプト生成に失敗しました")

    claude_prompt = st.session_state.get(f"claude_issue_prompt_{issue_number}")
    if claude_prompt:
        st.text_area("Claude Code用プロンプト", value=claude_prompt, height=300,
                     key=f"claude_prompt_area_{issue_number}")

    codex_prompt = st.session_state.get(f"codex_issue_prompt_{issue_number}")
    if codex_prompt:
        st.text_area("Codex用プロンプト", value=codex_prompt, height=300,
                     key=f"codex_prompt_area_{issue_number}")
