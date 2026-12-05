#!/usr/bin/env python3
"""
oscss-wp-nihongo の新規記事 Markdown (content/posts/*.md) に対する
決定的品質・規約ゲート検証スクリプト。
"""

import argparse
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

ALLOWED_PREFIXES = {
    "くらべてみました": "くらべてみました：",
    "街角サバイバル": "街角サバイバル：",
    "ことばのあや": "ことばのあや：",
    "カルチャーショック": "カルチャーショック：",
}


def strip_ruby_and_tags(text: str) -> str:
    text = re.sub(r"<rt>.*?</rt>", "", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)
    return text


def verify_markdown(md_path: Path) -> tuple[list[str], dict]:
    errors = []
    if not md_path.exists():
        return [f"ファイルが存在しません: {md_path}"], {}

    raw = md_path.read_text(encoding="utf-8")
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.DOTALL)
    if not fm_match:
        return ["YAML Frontmatter (--- ... ---) が見つかりません。"], {}

    fm, body = fm_match.group(1), fm_match.group(2)

    def get_field(name: str) -> str:
        m = re.search(rf'^{name}:\s*["\']?(.*?)["\']?\s*$', fm, re.M)
        return m.group(1).strip() if m else ""

    title = get_field("title")
    desc = get_field("description")
    slug = get_field("slug")
    date_str = get_field("date")
    thumb = get_field("thumbnail")
    jlpt = get_field("jlpt")

    cats = re.findall(r"categories:\s*\n((?:\s*-\s*.*?\n)+)", fm)
    cat_list = []
    if cats:
        for line in cats[0].strip().splitlines():
            val = re.sub(r'^\s*-\s*["\']?', "", line).rstrip("\"', ")
            if val:
                cat_list.append(val)

    if not title:
        errors.append("title が未設定です。")
    else:
        if "<ruby>" in title or "<rt>" in title:
            errors.append("タイトル(frontmatter)に <ruby>/<rt> タグを含めることは禁止です。")
        if len(title) < 30 or len(title) > 65:
            errors.append(f"タイトル文字数がSEO推奨範囲外です ({len(title)}文字 / 推奨30〜60文字)。")

    if not cat_list:
        errors.append("categories が未設定です。")
    else:
        primary_cat = cat_list[0]
        expected_prefix = ALLOWED_PREFIXES.get(primary_cat)
        if not expected_prefix:
            errors.append(f"未知のカテゴリーです: {primary_cat}")
        elif title and not title.startswith(expected_prefix):
            errors.append(f"タイトル先頭に正式プレフィックス '{expected_prefix}' がありません。")

    if not desc:
        errors.append("description (メタディスクリプション) が未設定です。")
    elif len(desc) < 90 or len(desc) > 150:
        errors.append(f"description文字数が推奨範囲外です ({len(desc)}文字 / 目安100〜140文字)。")

    if not slug or not re.match(r"^[a-z0-9-]+$", slug):
        errors.append(f"slug は英小文字・数字・ハイフンのみにしてください: {slug!r}")

    if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\+09:00)?$", date_str):
        errors.append(f"date 形式が不正です (YYYY-MM-DDTHH:MM:SS+09:00): {date_str!r}")

    if not jlpt:
        errors.append("jlpt レベルが未設定です。")

    if not thumb or not thumb.endswith(".webp"):
        errors.append(f"thumbnail は .webp を指定してください: {thumb!r}")
    elif not (PROJECT_ROOT / thumb).exists():
        errors.append(f"thumbnail 画像ファイルが存在しません: {thumb}")

    # 本文チェック
    if re.search(r"^#\s+", body, re.M):
        errors.append("本文内に H1 (# ) 見出しは使用禁止です (H2 ## から開始)。")

    headings = re.findall(r"^(#{2,4})\s+", body, re.M)
    prev_level = 2
    for idx, h in enumerate(headings):
        lvl = len(h)
        if idx == 0 and lvl != 2:
            errors.append("本文の最初の見出しは H2 (## ) である必要があります。")
            break
        if lvl > prev_level + 1:
            errors.append(f"見出し階層の飛び級があります (H{prev_level} -> H{lvl})。")
            break
        prev_level = lvl

    # ** アスタリスクチェック（会話行の `> <emoji> **名前**：` はパーサー仕様として除外）
    for lineno, line in enumerate(body.splitlines(), start=1):
        if re.match(r"^>\s*[^\s*]+\s*\*\*[^*]+\*\*[:：]", line.strip()):
            continue
        if "**" in line:
            errors.append(f"本文 {lineno}行目に禁止記号 '**' が含まれています（<strong> を使用してください）。")
            break

    if '<div class="c-vocab-box">' not in body:
        errors.append('末尾の語彙BOX (<div class="c-vocab-box">) がありません。')

    # 本文挿入画像チェック
    img_matches = re.findall(r"!\[(.*?)\]\((assets/images/posts/[^)]+)\)", body)
    if not img_matches:
        errors.append("本文挿入画像 (![alt](assets/images/posts/...)) が最低1枚必要です。")
    else:
        for alt, rel_img in img_matches:
            if not alt.strip():
                errors.append(f"画像の alt 属性が空です: {rel_img}")
            if not (PROJECT_ROOT / rel_img).exists():
                errors.append(f"本文画像ファイルが存在しません: {rel_img}")

    clean_body = strip_ruby_and_tags(body)
    clean_body_no_ws = re.sub(r"\s+", "", clean_body)
    char_count = len(clean_body_no_ws)
    if char_count < 3500:
        errors.append(f"本文文字数が基準未満です ({char_count}文字 < 3,500文字)。")

    stats = {
        "title_len": len(title),
        "desc_len": len(desc),
        "body_chars": char_count,
        "headings": len(headings),
        "post_images": len(img_matches),
    }
    return errors, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify oscss-wp-nihongo post markdown quality & invariants.")
    parser.add_argument("files", nargs="+", help="Markdown file path(s) to verify")
    args = parser.parse_args()

    has_error = False
    for f in args.files:
        p = Path(f)
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        errs, stats = verify_markdown(p)
        rel = p.relative_to(PROJECT_ROOT) if p.is_relative_to(PROJECT_ROOT) else p
        if errs:
            has_error = True
            print(f"[FAIL] {rel}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(
                f"[PASS] {rel} | title={stats['title_len']}字 | desc={stats['desc_len']}字 "
                f"| body={stats['body_chars']}字 | h={stats['headings']} | imgs={stats['post_images']}"
            )
    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main())
