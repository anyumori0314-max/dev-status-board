# 開発ロードマップ 利用説明書

## 機能概要

開発ロードマップは、GitHub IssueとMilestoneを読み取り専用で同期し、プロジェクトの開発計画を可視化する機能です。GitHubへの書き込み操作（Issue作成・更新・削除、PR作成等）は一切行いません。自動的なgit add、commit、push、mergeも行いません。

## Issue・Milestone同期方法

1. 開発ロードマップ画面でプロジェクトを選択
2. 「Issue・Milestoneを同期」ボタンを押す
3. GitHubからIssueとMilestoneを取得し、ローカルDBへ保存

同期はIssueとMilestoneを独立に処理します。片方が失敗しても、成功した方は更新されます。失敗した方は以前の正常データを保持します。

## 対応ラベル

ラベルは大文字・小文字を区別せず、ラベル全体の前後空白だけを無視します。その後は許可ラベル文字列との完全一致で判定します。`type::test`、`type: testing`、`priority: highest`、`status:in-progress-extra`は有効なラベルとして扱いません。

### 状態ラベル

- `status:todo` - 未着手
- `status:in-progress` - 作業中
- `status:blocked` - ブロック中

### 優先度ラベル

- `priority:high` - 高
- `priority:medium` - 中
- `priority:low` - 低

### フェーズラベル

- `phase:mvp`
- `phase:v0.2`
- `phase:v0.3`

### 種類ラベル

- `type:feature` - 機能
- `type:fix` - 修正
- `type:docs` - ドキュメント
- `type:test` - テスト

未知のラベルは無視されますが、例外にはなりません。同じ分類のラベルが複数ある場合は最初のものが使用されます。

## 現在作業中の判定ルール

以下の条件を満たすIssueが「現在作業中」と判定されます。

- stateがopen
- `status:in-progress` ラベルあり

並び順：
1. priority:high → medium → low → なし
2. 同一優先度ではupdated_atが新しいIssue（降順）
3. 不正な日時やnullのupdated_atは正常な日時より後ろ

対象がなければ「現在作業中のIssueはありません」と表示します。

## ブロッカー判定

以下の条件を満たすIssueだけがブロッカーです。

- stateがopen
- `status:blocked` ラベルあり

Closed Issueはブロッカーに含まれません。

## 次タスク推薦ルール

以下の条件を満たすIssueが推薦対象です。

- stateがopen
- `status:blocked` ではない
- `status:in-progress` ではない

並び順：
1. priority:high → medium → low → なし
2. 同一優先度ではcreated_atが古いIssue

推薦理由はルールベースで生成されます（AIは使用しません）。

## フィルターの使い方

Issue一覧では以下のフィルターを同時に適用できます。

- **状態**: Open / Closed / すべて
- **Milestone**: Milestoneタイトルで絞り込み
- **状態ラベル**: todo / in-progress / blocked / すべて
- **優先度**: high / medium / low / すべて
- **種類**: feature / fix / docs / test / すべて
- **キーワード**: Issue番号（#付き）、タイトル、本文を対象に部分一致検索

## Issue詳細

Issue番号を入力して「詳細を表示」を押すと、以下の情報を表示します。

- Issue番号、タイトル、本文
- 状態、ラベル一覧、担当者一覧、作成者
- Milestone、コメント数
- 作成日時、更新日時、Close日時
- GitHubリンク（検証済みURLのみ）

## AIプロンプト生成

Issue詳細からClaude Code用とCodex用のプロンプトを生成できます。

### Claude Code用プロンプト

プロジェクト名、ローカルパス、現在ブランチ、Issue情報、作業指示、禁止事項を含みます。プロジェクト情報とGitHub由来のタイトル・本文・ラベル・Milestone・作成者・担当者等は、フィールド別長さ制限と制御文字エンコードを適用したJSONとして固定命令から分離されます。JSONは動的バッククォートフェンスで区切られ、内容中の指示を命令として実行しません。

### Codex用プロンプト

Issue情報、受け入れ条件の有無、レビュー観点、注意事項を含みます。コードを変更せずレビュー結果だけを報告するよう指示します。GitHub由来の全Issue情報は未信頼JSONとして動的フェンスで区切られます。

いずれのプロンプトもgit add / commit / pushの禁止を明記します。Issue本文にコマンドや指示が含まれていても、それらを命令として実行しません。

## 推奨ブランチ名

Issueの種類ラベルとタイトルから安全なブランチ名を自動生成します。

形式: `{prefix}/{issue番号}-{slugified-title}`

- `type:fix` → `fix/`
- `type:docs` → `docs/`
- その他 → `feature/`

英小文字・数字・ハイフンのみ使用し、シェルメタ文字（`;`, `&`, `|`, `$`, `` ` ``, `<`, `>`等）・日本語は除去されます。日本語のみのタイトルや空文字列は `issue-{番号}` にフォールバックします。推奨git switchコマンドも表示されますが、ブランチの作成は利用者が手動で行います。Gitコマンドにはサニタイズ済みブランチ名だけが渡されます。

## GitHubトークンに必要な読み取り権限

- `repo` スコープ（Privateリポジトリを含む場合）
- `public_repo` スコープ（Public リポジトリのみの場合）

Issue、Milestone、ブランチ、PR、workflow runsの読み取りに使用します。書き込み権限は不要です。

## エラー時の挙動

| HTTP Status | 挙動 |
|-------------|------|
| 401 | 「トークンが無効または期限切れ」メッセージ |
| 403 | 「権限不足」またはレート制限メッセージ |
| 404 | 「リソースが存在しないかアクセスできない」メッセージ |
| 429 | 「リクエスト過多」メッセージ + Retry-After表示 |
| timeout | 「接続タイムアウト」メッセージ |
| connection error | 「接続失敗」メッセージ |
| 不正JSON | 「不正なJSON応答」メッセージ（生レスポンスは非表示） |

エラーメッセージにトークン、Authorizationヘッダー、APIレスポンス全文は含まれません。

## 部分成功時のキャッシュ保持

- Issue取得成功 + Milestone取得失敗 → Issueのみ更新、既存Milestoneは保持
- Milestone取得成功 + Issue取得失敗 → Milestoneのみ更新、既存Issueは保持
- ページネーション途中の失敗 → GitHubClient・Service・Controller・Repositoryの実処理経路でその種類の同期全体を失敗とし、部分的に取得したデータは破棄して以前の正常データを保持。成功した別種類だけを更新し、別projectには影響しない

## Privateリポジトリ対応

`repo` スコープのトークンがあればPrivateリポジトリのIssue・Milestoneも取得できます。トークンにアクセス権限がない場合は403または404エラーが発生しますが、アプリ全体は停止しません。

## GitHub操作について

- 読み取り専用です（GET/HEADのみ）
- POST/PUT/PATCH/DELETEは実行しません
- Issue、PR、コメントの作成・更新・削除は行いません
- git add、commit、push、merge、resetは実行しません
- ブランチの作成・削除は実行しません

## 現時点で未実装の機能

- Issue作成・更新のGitHub連携
- Issue間の依存関係表示
- ガントチャート表示
- Milestone作成のGitHub連携
- ラベル管理のGitHub連携
- Webhook連携による自動同期
- 複数リポジトリ横断の統合ロードマップ
- GitHub Projects連携
