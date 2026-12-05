# oscss-wp-nihongo プロジェクト個別ルール & 憲章

本リポジトリは、日本語Webサイト向けに最適化されたモダンで保守性の高いWordPressカスタムテーマ「oscss-wp-nihongo」のコードベースです。

---

## 📜 プロジェクト開発・ドキュメント運用憲章

1. **第 1 条: 正本はコード (Code is Single Source of Truth)**
   テーマテンプレート（`.php`）、スタイル（`assets/css/`）、およびスクリプト（`assets/js/`）が常に一次情報（正本）である。
2. **第 2 条: ドキュメントは「なぜ」と「不変条件」に特化する (Document the "Why" and Invariants)**
   ドキュメントには「日本語組版・タイポグラフィの設計思想」「PHPモジュール分離の理由」「セキュリティ・エスケープ規約」を記述する。
3. **第 3 条: PR 同梱の同時更新 ＆ 日本語記述 (Definition of Done & Japanese PR)**
   機能追加・テンプレート改修時は、対応する `docs/` 配下の仕様書およびADRの更新を必須とし、PRは日本語で記述する。
4. **第 4 条: アーキテクチャ変更の ADR 記録義務 (Mandatory ADR Trail)**
   新しいフック体系の導入やCSS/JSビルドパイプラインの変更等は `docs/adr/` に記録する。

---

## 🐝 SWARMエージェント編成 ＆ 4役分離 (Multi-Agent Swarm & RSI)

- **WP-Supervisor**: WBS・全体進行、4大カテゴリー投稿バランス管理。
- **Theme-Developer**: `functions/` 配下のモジュール分割（`oscss_` プレフィックス）、出力エスケープ（`esc_html`, `esc_attr`, `esc_url`）徹底。
- **Content-Writer**: 連載記事執筆、BLUF原則、`**` 禁止・`<strong>` 強調。
- **Thumbnail-Artist**: 主人公オスカー画像生成、多彩なポーズ・装備品切り替え。
- **SNS-Growth-Expert**: 本PJ公式X [`@nihongooscss`](https://x.com/nihongooscss) 専用運用（[`.gemini/agents/sns-growth-expert.md`](file:///c:/Users/user/git/oscss-wp-nihongo/.gemini/agents/sns-growth-expert.md)）。メインサイトの `@ChairOscar` と混同しないよう `target_handle="nihongooscss"` に完全分離。
- **Flame-Prevention-Guardian**: SNS炎上・怪しい発言・迷惑行為助長・実在商標/差別表現の防止監査。
- **Red Team QA**: SEO・画像・PC（1280px+）/ SP（375px）画面崩れの独立監査役（差し戻し上限3回）。
- **Security Guardian（不変コア / 絶対拒否権）**: コード変更およびRSI自己改修案を独立コンテキストで6大セキュリティ監査する専任役（[`.gemini/agents/security-guardian.md`](file:///c:/Users/user/git/oscss-wp-nihongo/.gemini/agents/security-guardian.md)）。

---

## 🛠️ テーマ設計 ＆ 記事コンポーネント不変規約

1. **PHPモジュラー設計**: `functions.php` 直書きを避け、`functions/{action,filter,shortcode,utility}.php` に責務分割する。
2. **日本語UI/UX**: 8pt Gridシステム、行高 `1.75`・字間 `0.03em`、BEM命名規則を遵守する。
3. **Markdown記号 `**` 禁止（No Asterisks Policy）**: 強調は必ず HTML `<strong>` を使用し、画面への `**` 露出を防止する。
4. **閲覧数ゼロスタート原則**: 新規投稿の初期PV（`_oscss_post_views`）は必ず `0` から開始し、ダミー数値を付与しない。
5. **JLPT語彙標準**: 公式語彙辞書カバレッジに基づき `python scripts/core/check_post_jlpt.py` で客観判定する（正本: [`docs/domains/jlpt-vocabulary-standard.md`](file:///c:/Users/user/git/oscss-wp-nihongo/docs/domains/jlpt-vocabulary-standard.md)）。
6. **セクション分割 ＆ 広告遮断 (ADR 0006)**: `oscss_wrap_and_protect_entry_sections()` により `<h2>` / `.c-vocab-box` 境界で分割し、セクション内およびSP割り込み広告を100%遮断する（正本: [`docs/domains/article-display-and-ad-standards.md`](file:///c:/Users/user/git/oscss-wp-nihongo/docs/domains/article-display-and-ad-standards.md)）。
7. **語彙BOX・文字数・安全ルビ標準 (ADR 0003)**:
   - 末尾語彙は `<div class="c-vocab-box">` のみを正本とし、手書き箇条書きとの二重化を禁止。
   - 全記事 **3,500文字以上（読了目安7〜9分）** を標準とする。
   - タイトル（frontmatter `title:`）にはルビを振らず、本文漢字のみ `<ruby>漢字<rt>ふりがな</rt></ruby>` を付与する。

---

## 📅 投稿・公開運用ルール（厳格遵守）

1. **投稿の承認必須原則**: ユーザーから明示的に**「投稿してOK」「公開してOK」「本番反映してOK」**があるまで、WordPress本番への投稿・予約・上書きは厳禁（ローカル `content/posts/` 作成にとどめる）。（※例外：週次RSI自己改善ループ起動時に本番予約投稿数が10件以下の場合のみ、事前承認済みの7ステップ自動予約投稿セットによる `future` 予約作成を許可。公開済み記事の上書き・即時 `publish` は引き続き厳禁）
2. **公開日時の自動計算（「投稿してOK」受領時）**:
   - 最新投稿公開日 `last_post_date` に対し `target_date = last_post_date + 1日` を算出。
   - `target_date` が過去〜当日の場合は本日 `08:00:00 JST`（`publish` / 8時前は予約）、未来日の場合は `target_date 08:00:00 JST`（`future`）。
3. **カテゴリー投稿数バランス**: 次回企画提案時は4大カテゴリー（`街角サバイバル` / `カルチャーショック` / `くらべてみました` / `ことばのあや`）の累計本数と直近ローテーションを事前集計する。
4. **予約・公開直後の自動Git同期**: 承認後のWordPress反映直後は [`scripts/deployment/sync_git_after_schedule.py`](file:///c:/Users/user/git/oscss-wp-nihongo/scripts/deployment/sync_git_after_schedule.py)（`--execute`）を実行し、リモート `main` との差分ゼロを維持する。
5. **タイトル命名規則**: 全タイトル先頭に正式カテゴリー名＋全角コロン（例: `くらべてみました：`、`街角サバイバル：`）を必須付与する（「くらべて納得！」等の表記揺れ禁止。詳細: [`docs/domains/post-title-guidelines.md`](file:///c:/Users/user/git/oscss-wp-nihongo/docs/domains/post-title-guidelines.md)）。

---

## 🔍 専門品質ゲート ＆ ライフサイクルフック（Skill外出し参照）

1. **SEO専門レビュー ＆ 週次監査**: 記事保存・公開前および毎週月曜 `09:00 JST` の監査では、[`.gemini/skills/seo-reviewer/SKILL.md`](file:///c:/Users/user/git/oscss-wp-nihongo/.gemini/skills/seo-reviewer/SKILL.md) の10大SEO品質ゲート合格を必須とする。
2. **サムネイル ＆ 挿入画品質ゲート**: 画像生成・保存・公開前には、必ず事前に [`.gemini/skills/image-reviewer/SKILL.md`](file:///c:/Users/user/git/oscss-wp-nihongo/.gemini/skills/image-reviewer/SKILL.md) を開き、以下を100%遵守する：
   - 正本 `hero-oscar.png` ＆ `zenzen-daijoubu-reassurance.jpg` 準拠（**5頭身・スリム顎・クリーンアニメ調・腕2本/5本指・毎回ポーズ変更**）。
   - 4大カテゴリー別統一規格（街角サバイバルの毎回ダンジョン固有装備変更、ことばのあや耳ペン、くらべてみました対比カード、カルチャーショック左上カード）。
   - 本文挿入画の最低1枚配置、英語混入ゼロ、机上PAD1台・モニター背面無地、および**実在企業名・商標・ロゴの完全排除**。

---

## 🔄 Lv.2 領域限定RSI（再帰的自己改善）不変境界

- **不変コア（書込厳禁）**: 本 `.gemini/GEMINI.md`（200行上限）、`security-guardian.md`、`evals/rsi_golden_cases.json`、`scripts/run_rsi_evals.py`。
- **可変領域**: `.gemini/skills/*/SKILL.md`（220行上限・剪定必須）および `scripts/rsi_tools/`（詳細は [`docs/ops/rsi-operations.md`](file:///c:/Users/user/git/oscss-wp-nihongo/docs/ops/rsi-operations.md) 参照）。
