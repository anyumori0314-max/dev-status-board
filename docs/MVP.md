# MVP仕様

MVPはGitHubとローカルGitを読み取り、複数プロジェクトの状況を一覧化します。Issue数も表示し、CursorまたはVS Code、PowerShell、検証済みGitHub URLから開発を開始できます。VS Codeは `code` CLIを使用し、PATHに `code` コマンドが必要です。CursorとVS Codeの起動可否は別々に判定します。

同期対象はリポジトリ、ブランチ、Pull Request、Issue、workflow runs、README/MVP/MVC/BEST_PRACTICESの存在です。開発ロードマップ画面ではMilestoneとIssue（Pull Request除外済み）を同期します。リストAPIは `per_page=100` で最大ページ数を制限した共通ページネーションを使います。

同期は成功・部分成功・失敗に分類します。APIごとに成否を管理し、失敗項目は既存の正常値を保持します。全GitHub取得が失敗した場合は新しいリポジトリスナップショットを保存しません。

`branch_snapshots` は追記型履歴ではなく最新状態キャッシュです。取得成功時のみトランザクション内で置換し、成功かつ0件ならクリア、失敗時は保持します。

開発ロードマップではIssueとMilestoneの全項目（body、author、複数assignees、closed_at、comments_count、created_at、updated_at等）を保持し、ラベル解析（外側の空白と大小文字だけを正規化した完全一致）、現在作業中判定（優先度順 + updated_at降順）、ブロッカー判定、次タスク推薦をルールベースで提供します。旧スキーマDBからのatomicなマイグレーション（不足列・旧assignee移行・重複整理・UNIQUE/通常INDEX追加・rollback・冪等）に対応します。GitHub由来のIssue情報はフィールド別長さ制限と制御文字エンコードを適用したJSONとして固定命令から分離し、動的フェンス内へ格納します。Issue一覧はフィルター・キーワード検索に対応し、Issue詳細表示とAIプロンプト生成、推奨ブランチ名生成を含みます。Dashboard上に各プロジェクトのロードマップ概要を表示します。

MVPはGit add/commit/push/pull/merge/reset/checkout/clean、およびGitHub上の作成・更新・削除を実行しません。
