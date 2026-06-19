# ベストプラクティス

## セキュリティ

- トークンは `.env` からのみ読み、ソース、ログ、利用者向け例外、画面、DBへ保存しない。
- subprocessは `shell=True` を使わず、引数配列とタイムアウトを使う。
- CursorとVS Codeは `shutil.which` で取得したフルパスを配列形式で `subprocess.Popen` へ渡す。起動可否は別々に判定する。
- PowerShellは検証済みディレクトリを `cwd` として渡し、パスを `-Command` に埋め込まない。
- GitHubブラウザURLはHTTPS、許可ホスト、資格情報なし、制御文字なしを検証する。
- Gitは rev-parse、branch --show-current、status --porcelain、rev-list、log の固定読み取り形だけを実行直前に許可する。

## データと同期

- SQLite移行は既存データを削除せず、冪等かつ可能な範囲でトランザクション化する。
- APIの正常な0件と失敗を区別し、部分失敗では失敗項目の既存値を保持する。
- branch_snapshotsは最新キャッシュとして、成功時だけトランザクション置換する。
- 一覧APIは `per_page=100`、タイムアウト、最大ページ数を設定する。

## レイヤー

ViewはControllerだけを利用し、Controllerのprivate属性へ触れません。外部コマンド探索（Cursor、VS Code、PowerShell）はAppLauncherServiceへ集約し、NextActionServiceは受け取った純粋な値だけで提案します。
