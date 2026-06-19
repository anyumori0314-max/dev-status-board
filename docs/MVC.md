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

`ProjectController` はプロジェクトと表示用スナップショットを提供し、`SyncController` はAPIごとの同期成否、更新項目、失敗項目、既存値保持の有無を返します。`LauncherController` はCursor、VS Code、PowerShell、ブラウザ起動を仲介します。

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
