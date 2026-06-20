# ベストプラクティス

## セキュリティ

- トークンは `.env` からのみ読み、ソース、ログ、利用者向け例外、画面、DBへ保存しない。
- subprocessは `shell=True` を使わず、引数配列とタイムアウトを使う。
- CursorとVS Codeは `shutil.which` で取得したフルパスを配列形式で `subprocess.Popen` へ渡す。起動可否は別々に判定する。
- PowerShellは検証済みディレクトリを `cwd` として渡し、パスを `-Command` に埋め込まない。
- GitHubブラウザURLはHTTPS、許可ホスト、資格情報なし、制御文字なしを検証する。
- Gitは rev-parse、branch --show-current、status --porcelain、rev-list、log の固定読み取り形だけを実行直前に許可する。
- Issue/MilestoneのURLはHTTPS + github.com/www.github.comドメインのみ許可し、不正URLはクリック可能リンクとして表示しない。不正ポート、userinfo、percent-decode後のC0/DEL制御文字を拒否し、二重エンコードも反復decodeして検査する。
- Issueタイトル・本文・ラベル・Milestone・作成者・担当者等は未信頼の外部データとして、フィールド別長さ制限と制御文字エンコードを適用したJSONへ格納する。JSONは内容中のバッククォート連続数より長い動的フェンスで区切り、固定命令から分離して命令として実行しない。
- 推奨ブランチ名にはシェルメタ文字を含めず、英小文字・数字・ハイフン・スラッシュ（prefix区切り）のみ使用する。Gitコマンドにはサニタイズ済みブランチ名だけを渡す。
- GitHubへのPOST/PUT/PATCH/DELETE、eval、exec、unsafe_allow_html、SQL文字列連結は禁止。

## データと同期

- SQLite移行は既存データを削除せず、冪等かつ可能な範囲でトランザクション化する。
- APIの正常な0件と失敗を区別し、部分失敗では失敗項目の既存値を保持する。
- branch_snapshotsは最新キャッシュとして、成功時だけトランザクション置換する。
- milestones、roadmap_issuesも同様にトランザクション置換する。
- roadmap_issuesとmilestonesには(project_id, github_number)のUNIQUE制約を設ける。
- 重複データが存在する場合はマイグレーション時に最新1件（snapshot_at降順）を保持し、他を削除する。旧assigneeはJSON配列形式のassigneesへ移行する。列追加、重複整理、UNIQUE INDEX、通常INDEXは同一トランザクションで実行し、途中失敗時はすべてrollbackする。
- 必要なインデックスを設定する（project_id、state、milestone_number、updated_at）。
- 一覧APIは `per_page=100`、タイムアウト、最大ページ数を設定する。
- Issue APIからPull Requestを除外する（`pull_request`キーの有無で判定）。
- ページネーション途中の失敗では不完全データで既存キャッシュを置き換えない。GitHubClientからRepositoryまで例外を伝播し、部分的に取得したページデータは破棄する。IssueとMilestoneは独立に同期し、別projectのキャッシュへ影響させない。
- Issue取得とMilestone取得は独立に成否判定し、片方の失敗が他方に影響しない。

## エラー処理

- トークン未設定はIssue/Milestone取得時にも検出する。
- owner/repo未設定は利用者向けエラーメッセージで明示する。
- 不正JSONはGitHubAPIErrorへ正規化し、生レスポンスを表示しない。
- HTTPエラーは401/403/404/429/timeout/connection errorを区別する。
- エラーメッセージにトークン、Authorizationヘッダー、APIレスポンス全文を含めない。

## レイヤー

ViewはControllerだけを利用し、Controllerのprivate属性へ触れません。外部コマンド探索（Cursor、VS Code、PowerShell）はAppLauncherServiceへ集約し、NextActionServiceは受け取った純粋な値だけで提案します。RoadmapControllerはRoadmapSummary DTOを通じてViewへ計算済みデータを渡し、ViewからServiceやRepositoryを直接importしません。
