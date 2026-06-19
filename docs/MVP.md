# MVP仕様

MVPはGitHubとローカルGitを読み取り、複数プロジェクトの状況を一覧化します。Issue数も表示し、CursorまたはVS Code、PowerShell、検証済みGitHub URLから開発を開始できます。VS Codeは `code` CLIを使用し、PATHに `code` コマンドが必要です。CursorとVS Codeの起動可否は別々に判定します。

同期対象はリポジトリ、ブランチ、Pull Request、Issue、workflow runs、README/MVP/MVC/BEST_PRACTICESの存在です。リストAPIは `per_page=100` で最大ページ数を制限した共通ページネーションを使います。

同期は成功・部分成功・失敗に分類します。APIごとに成否を管理し、失敗項目は既存の正常値を保持します。全GitHub取得が失敗した場合は新しいリポジトリスナップショットを保存しません。

`branch_snapshots` は追記型履歴ではなく最新状態キャッシュです。取得成功時のみトランザクション内で置換し、成功かつ0件ならクリア、失敗時は保持します。

MVPはGit add/commit/push/pull/merge/reset/checkout/clean、およびGitHub上の作成・更新・削除を実行しません。
