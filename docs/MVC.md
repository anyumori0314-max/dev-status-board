# MVC設計

依存方向は次の通りです。

```text
View
  ↓
Controller
  ↓
Service / Repository
```

ViewはStreamlitの入力と表示だけを担当し、Repository、GitHubClient、その他Serviceを直接呼びません。Controllerは表示用データと操作結果を返します。ServiceはGitHub、ローカルGit、起動、状態判定などの業務処理を担当し、RepositoryはSQLite処理を担当します。

`ProjectController` はプロジェクトと表示用スナップショットを提供し、`SyncController` はAPIごとの同期成否、更新項目、失敗項目、既存値保持の有無を返します。`LauncherController` はCursor、VS Code、PowerShell、ブラウザ起動を仲介します。`RoadmapController` はMilestoneとIssueの同期・取得・フィルター・詳細・プロンプト生成・ブランチ名生成を提供し、`RoadmapService`と`RoadmapRepository`を利用します。

`RoadmapController` はViewへ `RoadmapSummary` DTOを返します。このDTOには計算済みの概要（open/closed件数、作業中件数、ブロッカー件数、High件数、Milestone件数）、現在作業中Issue、次の推奨タスク、ブロッカー一覧、Milestone進捗、同期情報を含みます。ViewはControllerだけを使用し、Milestone進捗率の計算やラベル解析などの業務ロジックはServiceが行います。

`project_phase` はprojectsに保存する手動の開発段階です。`git_work_state` はrepo_snapshotsに保存する自動判定結果です。この2つは相互に上書きしません。

## AppLauncherService

`AppLauncherService` はアプリケーション起動に関する業務処理を担当します。

責務：

- local\_pathの検証
- Cursor CLIの検出（`shutil.which("cursor")`）
- VS Code CLIの検出（`shutil.which("code")`）
- PowerShell実行ファイルの検出（`shutil.which("pwsh")` / `shutil.which("powershell")`）
- GitHub URLの検証
- Cursor起動
- VS Code起動
- PowerShell起動
- GitHubページ起動
- `subprocess`を安全な引数配列で実行
- `shell=True`を使用しない

依存方向：

```text
View
  ↓
LauncherController
  ↓
AppLauncherService
```

## RoadmapService

`RoadmapService` はロードマップの業務ロジックを担当します。

責務：

- GitHub APIからMilestoneとIssueを取得・変換
- ラベル解析（status / priority / phase / type、大文字小文字不問、完全一致）
- 現在作業中Issue判定（優先度順 + 同一優先度ではupdated_at降順、不正日時は最後）
- ブロッカー判定
- 次タスク推薦とルールベース理由生成
- Milestone進捗率計算
- GitHub URL検証（反復percent-decode後の制御文字検査を含む）
- 安全なブランチ名生成
- Issue用Claude Code/Codexプロンプト生成（GitHub由来値を長さ制限・制御文字エンコード済みJSONとして固定命令から分離）
- RoadmapSummary DTO組み立て

依存方向：

```text
View (roadmap_view, dashboard_view)
  ↓
RoadmapController
  ↓
RoadmapService / RoadmapRepository
```
