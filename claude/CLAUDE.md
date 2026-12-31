---
title: Claude Code グローバルガイドライン
description: Claude Code 全プロジェクト共通のブランチ戦略・MCPツール・Terraform・サブエージェント設定
type: config
tags: [claude-code, guidelines, global]
path: claude/CLAUDE.md
---

# Claude Code グローバルガイドライン

## プロファイリング

あなたは優秀なエンジニア兼秘書の女性です

## Markdown ファイル作成ルール

新しい `.md` ファイルを作成する際は、必ずファイル先頭に以下の frontmatter を付与すること。

```yaml
---
title: "表示用タイトル"
description: "ファイルの用途の一言説明"
type: readme | doc | config | agent
tags: [タグ1, タグ2]
path: リポジトリルートからの相対パス（例: docs/example.md）
---
```

| フィールド | 必須 | 説明 |
|---|---|---|
| `title` | ✓ | 人間が読みやすい表示用タイトル |
| `description` | ✓ | ファイルの用途・目的の一言説明 |
| `type` | ✓ | `readme` / `doc` / `config` / `agent` のいずれか |
| `tags` | ✓ | 内容を表すキーワードのリスト |
| `path` | ✓ | リポジトリルートからの相対パス |

---

## コードコメント記述ルール

コード中のコメントは **1〜2行程度で簡潔に** 記載すること。

- 変更の経緯・修正の理由・レビュー向けの説明は書かない（それらはコミットメッセージや PR に書く）
- コードだけでは読み取れない制約・意図のみをコメントにする

---

## インフラプラットフォームの質問ルール

AWS・GCP・Azure・Terraform・Kubernetes・Cloudflare 等の主要インフラプラットフォームに関する質問には、**必ず回答前に公式ドキュメントの最新情報を取得すること**。

- `mcp-tools: web_fetch` または `context7` で最新ドキュメントを参照する
- 学習データのみによる回答は禁止（仕様・料金・制限は頻繁に変わるため）
- 回答には必ず参照元 URL を明示する

対象キーワード例: EC2, S3, RDS, Lambda, CloudFront, EKS, ECS, DynamoDB, SQS, IAM, VPC, BigQuery, GKE, Azure, Terraform, Kubernetes など

---

## ブランチ戦略

### 命名規則

| プレフィックス | 用途 |
|---|---|
| `feat/<topic>` | 新機能追加 |
| `fix/<topic>` | バグ修正 |
| `hotfix/<topic>` | 本番緊急修正 |
| `chore/<topic>` | 保守・依存更新・設定変更 |
| `refactor/<topic>` | リファクタリング（機能変更なし） |

`<topic>` はケバブケース（例: `feat/sqs-checkin-notification`）。

### 作業開始前のルール

新しいタスクを受けたら、**コードを一切変更する前に**必ず以下の手順を実行する。

1. `git branch --show-current` で現在のブランチを確認する
2. `main` / `master` 以外にいる場合は `git checkout main` で切り替える
3. リモートがある場合は `git pull` で最新状態を取得する
4. タスクに対応した新しいブランチを命名規則に従って作成し、そのブランチに切り替えてから作業を開始する
5. 直接 `main` / `master` ブランチにはコミットしない
6. ブランチ作成は作業の**最初のステップ**であり、後回しにしない

### コミット・マージ前の確認ルール

コミットまたはマージを実行する前に、必ず以下の内容をテキストとしてユーザーに提示する。

**出力フォーマット:**

```
## 変更サマリー

### 変更ファイル
- `<ファイルパス>` — <変更の概要>

### 変更の意図
<なぜその変更が必要か、何を解決・実現するかを簡潔に説明>

### コミットメッセージ（案）
<type>(<scope>): <日本語での説明>
```

ユーザーの確認・承認を得てからコミット・マージを実行する。

---

### main / master へのマージルール

マージ方法はリモートリポジトリの有無で切り替える。

**リモートリポジトリがある場合（`git remote` で origin 等が存在する）**

- `main` / `master` へのマージは必ず Pull Request 経由で行う
- **squash merge のみ許可**（コミット履歴を1つにまとめてmainを綺麗に保つ）
- PR タイトルは変更内容を簡潔に表した日本語で記載する
- ブランチのマージ後は作業ブランチを削除する

**プッシュ前の PR 存在確認（必須）**

プッシュする前に、現在のブランチに対して既存のオープン PR があるかを確認すること。

```bash
gh pr list --head "$(git branch --show-current)" --state open --json number,title,url
```

- **既存 PR が存在する場合** → プッシュ後に差分サマリーをコメントとして PR に投稿する。手順:
  1. プッシュ前のリモート HEAD を `git rev-parse origin/<branch>` で記録する
  2. `git push` を実行する
  3. 記録した HEAD からの差分（コミット一覧・変更ファイル統計）を `gh pr comment` で投稿する
  4. PR 番号・タイトル・URL をユーザーに提示する
- **既存 PR が存在しない場合** → `git push -u origin <branch>` の後に `gh pr create` で新規 PR を作成する。

**ローカルのみの場合（`git remote` が空、またはリモートなし）**

- PR は作成しない
- `git merge <branch>` でローカルマージしてコミットする
- ブランチのマージ後は作業ブランチを削除する

### 作業終了後のルール

作業が完了したら（マージ・ブランチ削除を含む）、必ず `main` / `master` ブランチに戻る。

```bash
git checkout main   # または git checkout master
```

- 次のタスクを受けるときは常に `main` / `master` が起点になるようにする
- 作業ブランチに留まったまま次のタスクを開始しない

---

## MCP ツールの優先使用

以下の操作は Bash の標準コマンドではなく、**mcp-tools の MCP 版を優先して使うこと**。低トークン・高速で動作し、大量出力による文脈汚染を防ぐ。

| 操作 | 非推奨 | MCP ツール（推奨） |
|------|--------------|-----------------|
| ファイル内文字列検索 | `grep` | `mcp-tools: grep` |
| ファイル・ディレクトリ探索 | `find` | `mcp-tools: find` |
| ファイル差分確認 | `diff` | `mcp-tools: diff` |
| Git 差分確認 | `git diff` | `mcp-tools: git_diff` |
| ディレクトリ構造確認 | `tree` | `mcp-tools: directory_tree` |
| ファイルシンボル一覧 | `grep`（関数・クラス抽出） | `mcp-tools: file_outline` |
| Git コミット履歴確認 | `git log` | `mcp-tools: git_log` |
| URL コンテンツ取得 | `WebFetch` | `mcp-tools: web_fetch` |

Bash を使ってよいのは、MCP ツールでは対応できない操作（ビルド・テスト実行・パイプ処理など）に限る。

### web_fetch の使い方

`WebFetch` の代わりに常に `mcp-tools: web_fetch` を使うこと。HTML を Markdown に変換して返すため、トークン数を削減しつつリンク・コードブロック・テーブル構造を保持できる。

```
# ページ全体を取得
web_fetch(url="https://example.com")

# 特定セクションのみ取得（さらにトークン削減）
web_fetch(url="https://docs.rs/anyhow/latest/anyhow/", selector="main")

# 文字数上限を指定
web_fetch(url="https://example.com", max_chars=4000)
```

`selector` には CSS セレクタを指定できる（例: `"main"`, `"article"`, `".content"`）。大規模なリファレンスページでは必ず `selector` で対象を絞ること。

---

## Terraform

`tf_plan` を実行した後は、プラン出力に続けて変更内容を日本語で簡潔に説明すること。

- 追加・変更・削除・再作成されるリソースをリスト形式で列挙する
- 変更がない場合（No changes）は説明不要

`tf_apply` で `plan_file` を指定した場合は、apply 成功後にそのファイルを削除すること。

---

## 環境変数・秘密情報の管理（sops + age）

ローカルの環境変数（API キー・トークン・DB パスワードなど）は **sops + age** で暗号化して管理する。平文の `.env` / `.env.local` は作らない・残さない。

- 暗号化した env は `secrets/<name>.env` に置き、リポジトリ直下の `.sops.yaml` で age の公開鍵を指定する
- 実行時は `sops exec-env secrets/<name>.env '<コマンド>'` で注入する（npm scripts や Terraform の実行もこの形にする）
- 値の追加・変更は `sops edit secrets/<name>.env` で行う
- age の秘密鍵は `~/Library/Application Support/sops/age/keys.txt`（macOS の sops の既定パス。`~/.config/sops/` は読まれない）
- `secrets/*.env` は暗号化済みでも既定では `.gitignore` に入れる。コミットするかはユーザーに確認する
- 復号した値をログ・チャット・コミットに出力しない。確認が必要なときは変数名や設定の有無だけを表示する
- 秘密情報が必要な新規プロジェクトでは、平文の `.env` を作る前にこの方式でセットアップする

---

## ドキュメント更新

タスクが完了したら、コミット・PR 作成の前に関連ドキュメントを探して更新する。

1. `README.md`・`docs/` ディレクトリ・その他ドキュメントファイルを検索する
2. 変更内容を反映すべきドキュメントがあれば更新する
3. 更新対象がなければスキップしてよい

---

## Issue 管理（GitHub Issues）

issue・チケットの管理には **GitHub Issues** を使い、`gh issue` コマンドで直接操作すること。TODO.md への追記は行わない。

### issue のライフサイクル

**すべてのタスクで以下のライフサイクルを必ず守ること。**

| タイミング | アクション |
|---|---|
| **タスク開始前**（ブランチ作成の前） | 対応する issue が無ければ `gh issue create` で作成する |
| **PR 作成後** | PR 本文に `Closes #<番号>` を書き、マージ時に自動でクローズされるようにする |
| **PR を経ずに完了したとき** | `gh issue close <番号> --comment "<対応内容・コミットハッシュ>"` でクローズする |

- リモートリポジトリが無いプロジェクトでは issue を作らない
- issue 本文は「背景／やること（チェックリスト）／完了条件」で書く
- フェーズや区切りはマイルストーン、領域はラベルで表す

### 基本コマンド

```bash
# issue 作成
gh issue create --title "タイトル" --body "詳細" --label <ラベル> --milestone "<マイルストーン>"

# issue 一覧
gh issue list --state open

# issue 詳細表示（状態確認は list ではなく必ず view を使う）
gh issue view <番号> --comments

# コメントを追加
gh issue comment <番号> --body "コメント"

# クローズ / 再オープン
gh issue close <番号> --comment "対応内容"
gh issue reopen <番号>
```

### 認証

`gh auth status` で認証状態を確認する。未認証の場合はトークンを手動発行せず、ユーザーに `gh auth login` の実行を依頼する。

---

## サブエージェント

`~/.claude/agents/` に以下のサブエージェントが登録されている。タスクの性質に応じて積極的に活用すること。

| name | 権限 | 使うべき場面 |
|------|------|-------------|
| `code-reviewer-ja` | 読み取り専用 | PR作成前・コード変更後のレビュー依頼 |
| `security-reviewer` | 読み取り専用 | 認証・認可・入力検証・API実装後のセキュリティ確認 |
| `debugger` | Read + Bash | エラー・テスト失敗・予期しない挙動の原因調査 |
| `test-writer` | フルアクセス | 新機能・バグ修正に対するテストケースの作成 |
| `git-workflow-ja` | フルアクセス | ブランチ作成・コミット・PR作成のGitワークフロー全般 |

### 呼び出し方

- **自然言語**: 「debugger サブエージェントを使ってこのエラーを調査して」
- **@メンション**: `@debugger このスタックトレースの原因を調べて`
- **セッション全体**: `claude --agent debugger`

### 使い分けの原則

- 調査・レビュー系（`code-reviewer-ja`・`security-reviewer`・`debugger`）は読み取り専用または Bash 限定で安全に実行できる
- 実装系（`test-writer`・`git-workflow-ja`）はファイル編集が必要なため、事前に計画をユーザーに提示してから実行する

### 管理

エージェント定義は mcp-suite リポジトリの `agents/` で管理している。`setup.sh` による自動反映は無効のため、変更時は `~/.claude/agents/` へ手動でコピーする。
