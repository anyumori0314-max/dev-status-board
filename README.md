# Dev Status Board

個人開発プロジェクトの開発フェーズとGit/GitHub作業状態を分けて管理するStreamlitアプリです。

## 実装済み機能

- GitHubリポジトリ、ブランチ、Pull Request、Issue、Actions、主要ドキュメントの読み取り同期
- `project_phase` の手動設定と、`git_work_state` の自動判定
- ローカルGit状態の読み取り、Cursor・VS Code・PowerShell・GitHubページからの開発開始
- GitHub APIのページネーション（リポジトリ、ブランチ、PR、Issue、workflow runs、Milestone）
- 同期結果の成功・部分成功・失敗表示と、失敗項目の既存正常値保持
- GitHub Issue・Milestone連携による開発ロードマップ表示
- ラベル解析（status / priority / phase / type、大文字小文字不問、完全一致）
- 現在作業中Issue判定（status:in-progress + 優先度順 + 同一優先度ではupdated_at降順）
- ブロッカー判定（status:blocked、Open Issueのみ）
- 次タスク推薦（ルールベース、推薦理由表示）
- Issue一覧フィルター（状態、Milestone、状態ラベル、優先度、種類、キーワード）
- Issue詳細表示（本文、ラベル、担当者、作成者、コメント数等）
- Issue用Claude Code/Codexプロンプト生成
- 安全な推奨ブランチ名生成
- Dashboard上の各プロジェクトロードマップ概要表示
- GitHub URL検証（HTTPS + github.com/www.github.comドメインのみ許可、不正ポート・エンコード済み制御文字・userinfo拒否、不正URLはリンクにしない）
- Issueタイトル・本文・ラベル・Milestone・担当者等を未信頼データとして長さ制限・制御文字エンコード済みJSONへ格納し、命令として実行しない
- 旧スキーマDBからのatomicなマイグレーション（列追加・旧assignee移行・重複整理・UNIQUE/通常INDEX追加・rollback・冪等）
- ページネーション途中失敗時は既存キャッシュを保持

## セットアップと起動

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\streamlit.exe run app.py
```

`.env` の `GITHUB_TOKEN` と `GITHUB_OWNER` を設定します。トークンは画面、ログ、例外、SQLiteへ保存しません。

## 状態モデル

`project_phase` は idea から completed までのプロジェクト全体の段階で、詳細画面から手動変更します。同期では上書きしません。`mvp_completed` のまま運用することも、機能拡張時に `feature_development` とすることもできます。

`git_work_state` は clean、uncommitted_changes、unpushed_commits、pr_required、under_review、actions_failed、main_reflected、unknown の作業状態で、同期時にローカルGitとGitHub情報から自動判定します。

## 安全性

Git/GitHubへの書き込み操作は行いません。Gitは固定の読み取りコマンドだけを実行します。CursorとVS Codeは `shutil.which` で取得したフルパスを `subprocess.Popen` へ配列形式で渡し、`shell=True` を使用しません。CursorとVS Codeの起動可否は別々に判定します。PowerShellは検証済みパスを `cwd` として渡し、コマンド文字列へ埋め込みません。ブラウザ起動は資格情報を含まない `https://github.com` / `https://www.github.com` URLだけを許可します。

## VS Codeで開く方法

1. プロジェクト詳細画面でローカルパスを登録する
2. 必要に応じて推奨エディタをVisual Studio Codeへ変更する
3. 開発開始画面を開く
4. 「VS Codeで開く」を押す

preferred\_editorがCursorでも、VS Code CLIが利用可能ならVS Codeボタンは使えます。推奨エディタとは別に、利用可能なエディタはすべてボタンとして表示されます。

### VS Code CLIの要件

VS Codeの`code`コマンドがPATHに登録されている必要があります。

Windowsでの確認コマンド：

```powershell
Get-Command code
python -c "import shutil; print(shutil.which('code'))"
```

正常な例：

```text
C:\Users\<USER>\AppData\Local\Programs\Microsoft VS Code\Bin\code.CMD
```

`code`が見つからない場合は以下を試してください。

- VS Codeを再起動する
- ターミナルを再起動する
- VS Codeのコマンドパレットから「Shell Command: Install 'code' command in PATH」を実行する
- PATH環境変数にVS Codeの`bin`ディレクトリが含まれていることを確認する

## 開発ロードマップ

開発ロードマップ画面はGitHub IssueとMilestoneを読み取り、プロジェクトの開発計画を可視化します。詳細は `docs/USER_GUIDE.md` を参照してください。

- マイルストーンごとにIssueをグループ化して表示
- マイルストーンの進捗をプログレスバーで表示（closed/total）
- ラベル解析による状態・優先度・フェーズ・種類の自動分類
- 現在作業中Issue、ブロッカー、次の推奨タスクの判定
- Issue一覧のフィルターとキーワード検索
- Issue詳細表示（本文、ラベル、担当者、作成者等）
- Issue用Claude Code/Codexプロンプト生成と推奨ブランチ名
- Dashboard上の各プロジェクトロードマップ概要
- Issue APIからPull Requestを自動除外
- ページネーション対応（Milestone、Issue共に最大2000件）
- 同期の部分失敗に対応（Milestone失敗時もIssueは同期可能、逆も同様）
- GitHub URL検証（不正URLはリンクとして表示しない、不正ポート・エンコード制御文字・userinfo拒否）
- GitHub由来のIssue情報は未信頼の外部データとして、長さ制限・制御文字エンコード済みJSONを動的フェンスで区切り、命令として実行しない
- 推奨ブランチ名にはサニタイズ済み文字列のみ使用（シェルメタ文字除去）
- ページネーション途中失敗では不完全データで既存キャッシュを置き換えない
- 旧スキーマDBからのatomicなマイグレーション（不足列追加・旧assignee移行・重複整理・UNIQUE/通常INDEX。途中失敗時は全変更をrollback）

## テスト

```powershell
$env:PYTHONDONTWRITEBYTECODE="1"
.\.venv\Scripts\pytest.exe -v -p no:cacheprovider --basetemp=.pytest_tmp
```
