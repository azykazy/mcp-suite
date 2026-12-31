---
title: mcp-suite
description: 自作 & OSS MCP と Claude Code / Codex 設定をまとめた個人用セットアップリポジトリ
type: readme
tags: [mcp, claude-code, codex, setup]
path: README.md
---

# mcp-suite

自作 & OSS MCP と Claude Code / Codex 設定をまとめた個人用セットアップリポジトリ。

## クイックスタート

```bash
git clone https://github.com/azykazy/mcp-suite.git
cd mcp-suite
bash setup.sh
```

Claude Code / Codex を再起動するとMCP・フックが有効になります。

## 構成

```
mcp-suite/
├── setup.sh              # セットアップスクリプト（1本で完結）
├── config/
│   └── mcp_settings.json # MCPサーバー設定テンプレート
├── claude/               # Claude Code グローバル設定
│   ├── CLAUDE.md         # 全プロジェクト共通ガイドライン
│   ├── settings.json     # 権限・フック設定
│   └── hooks/            # フック本体とテスト（~/.claude/hooks/ へコピー）
├── codex/                # Codex 設定・サブエージェント・hooks
├── .harness/config/      # ai-harness の設定（このリポジトリ専用）
├── custom/               # 自作MCPサーバー（ソースコード管理）
│   ├── mcp-tools/        # grep / diff / find（Rust実装）
│   └── terraform/        # Terraform操作MCP（Rust実装）
├── oss/                  # OSSのMCP情報・参照
│   ├── context7/         # ドキュメント取得MCP
│   ├── playwright/       # ブラウザ操作MCP
│   └── github/           # GitHub操作MCP
└── agents/               # Claude Code サブエージェント定義
    ├── code-reviewer-ja.md  # PR前の品質・設計レビュー（読み取り専用）
    ├── security-reviewer.md # セキュリティレビュー（読み取り専用）
    ├── debugger.md          # バグ・エラー原因調査（Bash可・編集不可）
    ├── test-writer.md       # テストケース設計・実装
    └── git-workflow-ja.md   # Gitワークフロー担当
```

## 含まれるMCP

### OSS

| MCP | 用途 | パッケージ |
|-----|------|-----------|
| context7 | ライブラリドキュメント取得 | `@upstash/context7-mcp` |
| Playwright | ブラウザ操作 | `@playwright/mcp` |
| GitHub | GitHub Issues / PR / リポジトリ操作 | `@modelcontextprotocol/server-github` |

### 自作

| MCP | 用途 | 実装 |
|-----|------|------|
| [mcp-tools](custom/mcp-tools/) | grep / diff / find（低トークン・高速） | Rust |
| [terraform](custom/terraform/) | Terraform plan / apply / state 操作 | Rust |

詳細は各ディレクトリの README を参照。

## 含まれるサブエージェント

| エージェント | 権限 | 用途 |
|------------|------|------|
| code-reviewer-ja | 読み取り専用 | PR前の品質・設計レビュー（日本語） |
| security-reviewer | 読み取り専用 | OWASP Top 10 ベースのセキュリティレビュー |
| debugger | Read + Bash | エラー・バグの原因調査 |
| test-writer | フルアクセス | テストケースの設計・実装 |
| git-workflow-ja | フルアクセス | ブランチ作成〜PRのGitワークフロー |

詳細は [agents/README.md](agents/README.md) を参照。

## ai-harness（このリポジトリ専用のガード）

このリポジトリでの Claude Code / Codex の操作は、[ai-harness-main](https://github.com/amagrammers/ai-harness-main) のフックでも検査される。

| プラグイン | 内容 |
|---|---|
| ai-harness-command | 強制 push、`.env` と `.harness/config/` への操作を禁止 |
| ai-harness-git-commit | `git commit -m` の形式を検査（`<type>(<scope>): <説明>`、タイトル72文字以内） |

- 設定は `.harness/config/` にある。エージェントからは変更できないため、手動で編集する
- 設定を変えたら `ai-harness-main --validate` で確認する（不正な設定では全操作がブロックされる）
- `ai-harness-main` が PATH に無い環境では検査が働かない

## 自作MCPの追加

1. `custom/<mcp-name>/` にソースを配置
2. `config/mcp_settings.json` に `mcpServers` エントリを追加
3. `bash setup.sh` を再実行

## サブエージェントの追加

1. `agents/<agent-name>.md` をエージェント定義フォーマットで作成（[詳細](agents/README.md)）
2. `~/.claude/agents/` へ手動でコピー（`setup.sh` による導入は無効化中）
3. Claude Code を再起動

## フック

| スクリプト | イベント | 役割 |
|---|---|---|
| `guard.py` | PreToolUse | プロジェクト外アクセス・main への直接コミット・秘密情報の露出などをブロック |
| `infra_docs_reminder.py` | UserPromptSubmit | インフラ関連の質問時に公式ドキュメント確認を促す |

プロジェクト外でも `~/.claude`、`~/.claude.json`、一時ディレクトリは許可しています。文字列ベースの検査による誤操作防止であり、サンドボックスの代わりにはなりません。

```bash
python3 -m unittest discover -s claude/hooks/tests
```

## 前提条件

- Python 3.9+（フック用）
- Node.js 18+
- jq（`sudo apt install jq` または `brew install jq`）
- Rust / cargo（mcp-tools ビルド用、`curl https://sh.rustup.rs -sSf | sh` または `mise use rust`）
