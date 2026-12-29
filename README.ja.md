# agent-methods

[English](README.md) | [简体中文](README.zh-CN.md) | **日本語**

Claude Code / ZCode 向けのマルチエージェント協働およびドキュメント出力メソッド集です。9 つの skill と 17 の agent を含みます。

| Skill | 役割 | トリガー | 詳細 |
|---|---|---|---|
| `expert-team` | 単一タスクのエキスパート流水線（調査／要件／設計／実装／レビュー／検証／ドキュメント／画像認識／セキュリティ／テスト設計） | `/expert-team` を明示的に実行 | [docs/expert-team.md](docs/expert-team.md) |
| `swarm` | agent 自己管理型：executive が閉ループ全体を所有し、最小十分なトポロジー（`lead-direct` または条件付き `director-fanout`）を選択 | `/swarm` を明示的に実行 | [docs/swarm.md](docs/swarm.md) |
| `xqc-swarm` | `swarm` の強化版：レビュー重視、大規模、予算を広めに解放 | `/xqc-swarm` を明示的に実行 | [docs/xqc-swarm.md](docs/xqc-swarm.md) |
| `council` | 議会式対抗分析：N 視点を並行 → 高信頼主張の対抗チェック → 合意攻撃 → 最終仲裁（読み取り専用） | `/council` を明示的に実行 | [docs/council.md](docs/council.md) |
| `combo` | 組み合わせ編成：議会が方向を確定 → エキスパート団が着地。段間は構造化 brief（`combo_brief.md`）で引き継ぎ | `/combo` を明示的に実行 | [docs/combo.md](docs/combo.md) |
| `anti-doc-ddos` | ユーザー向け出力の規範：構造の階層化 + 簡潔で無駄のない表現（AI の中間工程ドキュメントは対象外） | ユーザー向けドキュメント／回答の起稿時に自動ロード（明示実行も可） | [docs/anti-doc-ddos.md](docs/anti-doc-ddos.md) |
| `skill-creator` | skill の作成・改善・ベンチマーク（英語優先の執筆規約と出力言語ルールを内蔵） | skill の作成／編集／最適化時 | `skills/skill-creator/SKILL.md` |
| `commit-fusion` | 時間減衰型 git 履歴融合：古いコミットほど日／週／月／四半期／年単位で粗く統合、内容はバイト検証、タイムスタンプはバケット期間の起点に正規化 | `/commit-fusion` を明示的に実行 | `skills/commit-fusion/SKILL.md` |
| `expert-team-cleanup` | expert-team の期限切れ成果物をアーカイブ：各タスクルートの `.expert-team/artifacts/` を走査し、非アクティブなタスクの 7 日超レポートを `.expert-team/archive/` へ移動、二次整理可能な旧バッチを報告 | `/expert-team-cleanup` を明示的に実行 | `skills/expert-team-cleanup/SKILL.md` |

最初の 5 つはマルチエージェント協働の入口で、明示的に起動したときだけ動作します。`anti-doc-ddos` は横断的な執筆規範で、ユーザー向けの出力——レポート・設計書・レビュー・振り返り・まとめ・ガイド・実質的な回答——を生成する際に自動的に有効になり、**AI が生成する中間工程ドキュメント**（agent 間レポート、task order、台帳、`SUMMARY:` 行、証跡テーブル）は対象外です。どの入口も置き換えません。`skill-creator`、`commit-fusion` と `expert-team-cleanup` は独立ツールで、同じく明示実行のみです。

## 構造の全体像

```text
ユーザー ─▶ メイン会話
        ├─ /expert-team ─▶ orchestrator ─▶ 12 名のエキスパート（判定衝突の arbiter を含む）
        │
        ├─ /council ─▶ N 視点（平行）─▶ 対抗チェック ─▶ 合意攻撃 ─▶ 最終仲裁（議会内部ステップ）
        │
        ├─ /combo ─▶ 議会セグメント（方向を確定）─▶ combo_brief.md ─▶ エキスパート団セグメント（着地）
        │
        └─ /swarm または /xqc-swarm ─▶ executive（管理閉ループ + 最小十分なトポロジー）
                                     ├─▶ user-writer（executive の事実 brief からユーザー向けレポートを成文）
                                     ├─▶ lead-direct：lead → 同じ 12 名のエキスパート
                                     └─▶ director-fanout（2 つ以上の独立所有方向の場合のみ）：
                                           director → leads → 同じ 12 名のエキスパート

ユーザー向け出力 ──▶ メインモデルがユーザー向けレポート／ドキュメント／回答を書くとき anti-doc-ddos を自動ロード
                   （AI の中間工程ドキュメントは対象外；swarm のユーザー向けレポートは user-writer が成文）
```

協働入口は同じ agent ファイル群を共有し、違いは組織方法とガバナンスの強度だけです。swarm は **agent 自己管理型の閉ループ**です。executive がチャーター、トポロジー、スケジュール、検収、再作業、エスカレーション、報告を所有し、ホストの派遣・ワークフロー機能はその決定を実行または強制するだけです。1 つの生産方向は 1 つの workstream と 1 名の `swarm-lead` に対応します。問い、方法、証拠の所有権、受入基準が異なる証拠レーンは、同じレポートへ集約されても別方向です。2 つ以上の独立所有方向には、生産を行わない director と方向ごとの lead が必要です。`xqc-swarm` はレビュー強度と容量を変えますが、管理責任は変えません。委譲する各 manager は本番開始前に、自身の呼び出し可能な spawn/follow-up/message ツールを確認し nonce 往復を証明する必要があります。できない場合は `BLOCKED (manager_dispatch_unavailable)` で停止します。論理 appointment は follow-up で再利用し、同じ handle の transport continuation は別に記録します。最終レポートは論理管理グラフ、off-chain サービスレーン、独立した宿主 transport 診断、起動タイムラインを分けて表示します。`council` は終始読み取り専用で、agent ファイルではなく Workflow ツールを使います。`combo` は構造化 brief で 2 つのエンジンをつなぎます。`anti-doc-ddos` はすべての入口にまたがりますが、対象はユーザー向け出力に限ります。

## 選び方

| シナリオ | 使うもの |
|---|---|
| 1 つの開発タスクで「調査 → 設計 → コード変更 → 検証 → レビュー」が必要 | [`/expert-team`](docs/expert-team.md) |
| agent に閉ループ管理を任せ、本当に分離可能な作業単位がある場合だけ調整層を増やしたい大規模タスク | [`/swarm`](docs/swarm.md) |
| 同じく複雑だが、レビュー／再検証をより重視し、規模を大きく、判断をユーザーに投げ返したくない | [`/xqc-swarm`](docs/xqc-swarm.md) |
| 読み取り専用の多角度対抗分析／重要な結論の納品前クロスチェック | [`/council`](docs/council.md) |
| 対抗分析で方向を確定したうえで工程着地まで一気に | [`/combo`](docs/combo.md) |
| レポート・設計書・レビュー・振り返り・まとめ・長文回答を書く／直す | [`anti-doc-ddos`](docs/anti-doc-ddos.md) を自動ロード、または `/anti-doc-ddos` を明示実行 |
| 個人用シングルブランチリポジトリの commit 履歴が積み重なっており、統合・減衰圧縮したい | [`/commit-fusion`](skills/commit-fusion/SKILL.md) |
| 完了済みタスクの `.expert-team/` 成果物が積み重なり、アーカイブ整理したい | [`/expert-team-cleanup`](skills/expert-team-cleanup/SKILL.md) |
| 単発の小さな修正、一度の検索で答えられる質問、雑談 | メインモデルが直接処理 |

## リポジトリ構成

```text
agent-methods/
├── README.md                 # English
├── README.zh-CN.md           # 简体中文
├── README.ja.md              # 日本語
├── install.sh
├── docs/                     # 各 skill の詳細説明（現状は中国語）
│   ├── README.md             # ドキュメント索引
│   ├── expert-team.md
│   ├── swarm.md
│   ├── xqc-swarm.md
│   ├── council.md
│   ├── combo.md
│   └── anti-doc-ddos.md
├── skills/
│   ├── expert-team/SKILL.md
│   ├── swarm/
│   │   ├── SKILL.md
│   │   ├── references/{agent-owned-orchestration.md, agent-visualization.md, host-capabilities.json, host-relay-transport.md, report-template.html, governance.model.yaml, deployment.yaml}
│   │   └── tools/            # ポータブルなガバナンス検証器とスキーマ
│   ├── xqc-swarm/SKILL.md
│   ├── council/SKILL.md
│   ├── combo/SKILL.md
│   ├── anti-doc-ddos/
│   │   ├── SKILL.md
│   │   └── references/{TEMPLATES.md, WRITING_STYLE.md}
│   ├── skill-creator/        # skill 執筆と評価ツールキット
│   ├── commit-fusion/        # 時間減衰 git 履歴融合（手動実行のみ）
│   └── expert-team-cleanup/  # expert-team 期限切れ成果物アーカイブ（手動実行のみ）
└── agents/                   # 17 個：orchestrator + 12 名のエキスパート + 3 つの swarm 管理ロール + user-writer
```

## インストール

このディレクトリを固定の場所に置き、次を実行します：

```bash
cd /path/to/agent-methods
./install.sh
```

既定では既存の `~/.claude`、`~/.zcode`、`~/.agents` を検出し、9 つの skill と 17 の agent をシンボリックリンクします（いずれもなければ `~/.claude` を使用）。同名の項目が既にあれば `*.bak-<timestamp>` としてバックアップします。該当セッションを再起動すると有効になります。

よく使うオプション：

```bash
./install.sh --host all        # .claude / .zcode / .agents に同時にデプロイ
./install.sh --host claude     # Claude Code のみにデプロイ
./install.sh --copy            # シンボリックリンクではなくファイルをコピー
./install.sh --uninstall       # このスクリプトでデプロイしたリンク／コピーを削除
```

デプロイ先：

```text
~/.claude/skills/{swarm,xqc-swarm,expert-team,council,combo,anti-doc-ddos,skill-creator,commit-fusion,expert-team-cleanup}/SKILL.md
~/.claude/agents/{orchestrator,researcher,...,arbiter,swarm-lead,user-writer}.md
（~/.zcode、~/.agents も同じ構造）
```

## 使用前に確認する 2 点

1. **モデルマッピング**：agent ファイル内の `model: sonnet` は別名であり、ホスト側で実際のモデルにマッピングする必要があります（Claude Code / ZCode のモデル設定で構成）。モデルを変えるときはデプロイ層のマッピングだけを変更すればよく、このリポジトリのファイルは触りません。
2. **画像認識ロール**：`vision` はエキスパート団唯一の画像認識ロールです。マッピング先のモデルは画像入力に対応している必要があります。対応していない場合、画像を含むタスクは結果をでっち上げず、明示的にブロッカーを返します。

ホストが所有 manager に呼び出し可能なネスト派遣と follow-up を公開しない場合、協働入口は本番開始前に `BLOCKED (category: manager_dispatch_unavailable)` で停止します。メイン会話が派遣できるのは最初の orchestrator または executive だけで、階層を代行したり expert レポートを中継したりしません。manager は nonce で配達と同一 appointment の follow-up を先に証明します。transport session が後続メッセージを受け取れない場合、その manager が同じ論理 appointment と handle の continuation を記録します。メイン会話を中心とする平坦な transport star は能力ゲートの失敗であり、組織設計ではありません。ルート会話だけが `Agent`/`SendMessage` を持つシングルレベルホスト（例：ZCode）では、`skills/swarm/references/host-relay-transport.md` で定義された明示的な `transport_mode: host_relay` アダプターを使えます。manager は引き続き注文と受入を自ら書き、`RELAY_DISPATCH` / `RELAY_FOLLOWUP` 指令を出し、ルート会話は指令と成果物パス + `SUMMARY:` を機械的に中継するだけで管理権を持ちません。`anti-doc-ddos` はモデル別名やディスパッチツールに依存しません。

## 実行時に書き込まれるファイル

タスク中のレポートはタスクルート直下に書き込まれます。業務リポジトリの `.gitignore` に次を追加することをおすすめします：

```gitignore
.expert-team/
.swarm/
.governance/
```

| 入口 | 成果物の場所 |
|---|---|
| `expert-team` | `.expert-team/artifacts/<stage>-<expert>-<subtask>.md` |
| `swarm` / `xqc-swarm` | `.swarm/charter.md`、`.swarm/state.md`、`.swarm/artifacts/...`（自己完結 HTML レポート + `.md` ミラー、例：`EXEC_REPORT.html`/`.md`、`DIRECTOR_REPORT.md`、`LEAD_REPORT.md`）、ガバナンス実行時 `.governance/` |
| `council` | ファイル書き込みなし（読み取り専用）。成果物は会話で提示する分析裁定 |
| `combo` | タスクルートの `combo_brief.md`（議会セグメントの裁定）+ 着地セグメントの `.expert-team/artifacts/...` |
| `anti-doc-ddos` | 管理成果物なし。明示的なレビュー／改写時のみ新規ファイルを生成（既定 `<name>_clean.<ext>`、元ファイルは上書きしない） |

すべてのエキスパートレポートは再開と検収のため先頭に統一のサマリー行を持ちます。管理ロールは管理成果物だけを書き、`orchestrator` は `.expert-team/state/expert_team_state.md` と `.governance/capabilities/<run_id>/` の制限付きガバナンス記録を所有し、`user-writer` は `.swarm/artifacts/executive/` 配下のユーザー向けレポート HTML/MD だけを書きます。実際のコード変更は `coder` などの実行ロールがタスク票に従って行います。swarm と `xqc-swarm` の最終レポートには、台帳に基づく論理管理グラフ、別個の transport session 診断、起動時刻順のタイムラインも含まれます。`anti-doc-ddos` の自動ロードはホストが description で skill をトリガーする仕組みに依存します。自動ロードされない場合は `/anti-doc-ddos` を明示実行してください。対象はユーザー向け出力に限り、AI の中間工程ドキュメント（agent 間レポート、task order、台帳、`SUMMARY:` 行、証跡テーブル）はプロトコル形式を保ち、対象外です。

## さらに詳しく

- 各 skill の詳細説明：[docs/README.md](docs/README.md)
- 設計の要点・境界・品質ゲート：各 skill のドキュメントを参照。まずは [docs/swarm.md](docs/swarm.md) と [docs/anti-doc-ddos.md](docs/anti-doc-ddos.md) から。
