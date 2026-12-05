# RSI（再帰的自己改善）自律運用マニュアル ＆ 進化履歴台帳 (`oscss-wp-nihongo`)

本ドキュメントは、`oscss-wp-nihongo` における **Lv.2 領域限定・自律RSI（Bounded Recursive Self-Improvement）** の設計境界、5層セキュリティゲート、週次AGY CRON実行フロー、および進化履歴（前後比較スコア記録）を管理する正本です。

---

## 1. 可変領域（Mutable）と不変コア（Immutable Core）の厳格分離

報酬ハッキング（採点基準の改ざん）および権限逸脱を防止するため、AGY CRON（`sidecar.json`）の `access_grants` レイヤーで以下の権限分離を強制します。

| 区分 | 対象パス | RSI書込 | 役割・セキュリティ制約 |
| :--- | :--- | :---: | :--- |
| **不変コア**<br>*(Immutable)* | `.gemini/GEMINI.md`<br>`.gemini/agents/security-guardian.md`<br>`evals/rsi_golden_cases.json`<br>`scripts/run_rsi_evals.py` | ❌ **絶対禁止** | プロジェクト憲章（200行上限）、独立セキュリティ専門サブエージェント基準、独立Evaluator採点基準、X `@nihongooscss` 分離保護。 |
| **可変領域**<br>*(Mutable)* | `.gemini/skills/*/SKILL.md`<br>`scripts/rsi_tools/`<br>`docs/ops/rsi-operations.md`<br>`data/rsi/observations.jsonl` | ✅ **許可** | スキルの改善・知識剪定（Pruning: 220行以下維持）、決定論的Pythonチェッカーへのコード蒸留、観測ログ集約。 |

---

## 2. 週次AGY CRON 実行サイクル（毎週日曜 04:45 JST / `main` 基準）

常駐オートメーション `oscss-wp-nihongo-weekly-rsi`（[`sidecar.json`](file:///C:/Users/user/.gemini/config/sidecars/oscss-wp-nihongo-weekly-rsi/sidecar.json)）および `schedule` ツールにより、以下の**パートA（RSI自己改善）**と**パートB（予約投稿ストック自動補充）**を実行します。

### パートA：Lv.2 自律RSI 自己改善サイクル
1. **観測ログ集約 ＆ 汚染フィルタ**: `python scripts/record_rsi_observation.py aggregate --output scripts/scratch/rsi_aggregated.json` を実行し、`observations.jsonl` からプロンプト注入・秘密鍵混入を検疫除外した上で未処理課題を抽出する（0件時はパートAをスキップし、必ずパートBへ進む）。
2. **ベースライン計測（v1）**: `main` 最新状態で `python scripts/run_rsi_evals.py --output scripts/scratch/eval_v1.json` を実行し現行スコアを保存する。
3. **自己改修 ＆ ルール剪定（v2 Synthesis）**: `rsi/self-improve-YYYYMMDD` ブランチを切り、可変領域の `SKILL.md` 改修・不要記述の剪定（200行/220行基準維持）・`scripts/rsi_tools/` へのコード蒸留を実施する。
4. **【必須】独立セキュリティ専門サブエージェント監査（Security Veto Gate）**: コンテキストを分離した `Security Guardian`（[`security-guardian.md`](file:///c:/Users/user/git/oscss-wp-nihongo/.gemini/agents/security-guardian.md) / `security-review` 連携）が変更差分を6大観点で監査。`SECURITY_REJECT` 時は無条件でブランチ破棄（自動ロールバック / `git revert`）してパートBへ進む。
5. **独立Evals比較 ＆ 自動ロールバック（Selection Gate）**: `python scripts/run_rsi_evals.py --compare scripts/scratch/eval_v1.json` を実行。Exit Code `2` 時は即座に自動ロールバックしてパートBへ進む。
6. **回帰レビュー ＆ Lv.2 自動採用**: `main` 向け日本語PRを作成し、`@oscss_gemma` へ回帰レビューを依頼。`schedule` ツール（MaxIterations=10）で監視し、実際のLGTM返信着信を確認した後のみ `main` へ自動マージして下記台帳へ記録する。

### パートB：投稿予約数チェック ＆ 自動予約投稿補充（予約数 ≦ 10件時）
`python scripts/report_scheduled_posts.py --dry-run` で WordPress 本番の予約投稿数（`post_status='future'`）を確認し、**10件以下**の場合にのみ目標14件（1回最大7件）まで、1記事ごとに以下の**7ステップ・フルセット**を順番通りに実行して `future` 予約投稿を作成する（11件以上ある場合は補充せず終了）：
1. **トレンド調査**: GSC分析（`analyze_nihongo_search_console.py`）・カテゴリーバランス（`check_category_balance.py`）・重複監査（`audit_topic_duplicates.py`）・Webトレンド調査によりテーマ・公開日を決定。
2. **執筆**: `content/posts/YYYY-MM-DD-<slug>.md` を執筆（3,500字以上・BLUF・`<ruby>`・`<div class="c-vocab-box">`・`check_post_jlpt.py` 判定）。
3. **サムネ作成**: `image-reviewer` 準拠で `image-generator` によりサムネイル＆挿入画を生成し、`prepare_post_images.py` で `.webp`/`.jpg` 変換後に画像目視検証。
4. **文章レビュー**: `verify_post_markdown.py` ＋独立 `Content Reviewer` サブエージェントによる日本語校正・可読性・正確性審査。
5. **炎上チェック**: 独立 `Flame Prevention Guardian` サブエージェントによる6大炎上リスク審査。
6. **SEOレビュー**: 独立 `SEO & Image Reviewer` サブエージェントによる10大SEOゲート＆画像規格審査。
7. **予約投稿**: `schedule_posts.py --files <md_path> --execute` で SFTP 画像転送・`future` 予約登録（公開済み上書き厳禁）・キャッシュパージを実行し、生成ファイルのみ `main` へコミット同期。

---

## 3. RSI 進化履歴台帳（Evolution Ledger）

| 実施日 | 対象ブランチ / フェーズ | 改修・蒸留サマリー | Security監査 | Evalsスコア (v1 ➔ v2) | 判定 |
| :--- | :--- | :--- | :---: | :---: | :---: |
| 2026-12-02 | `initial-rsi-bootstrap` | Lv.2 領域限定RSI基盤構築（`GEMINI.md`・`image-reviewer` 剪定、`Security Guardian`・5層セキュリティ検査・週次AGY CRON配備） | ✅ PASS | `99.26` (`40/40` PASS) | ✅ 稼働準備完了 |
