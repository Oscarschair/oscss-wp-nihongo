#!/usr/bin/env python3
"""
生成済み画像（PNG/JPG等）を oscss-wp-nihongo 規格のサムネイル(.webp)または
本文挿入画像(.jpg + .webp)へ変換・配置する共通CLIスクリプト。
"""

import argparse
import os
import sys
from pathlib import Path
from PIL import Image

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
THUMB_DIR = PROJECT_ROOT / "assets" / "images" / "thumbnails"
POST_IMG_DIR = PROJECT_ROOT / "assets" / "images" / "posts"


def convert_to_rgb(img: Image.Image) -> Image.Image:
    if img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        bg.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
        return bg
    return img.convert("RGB") if img.mode != "RGB" else img


def fit_16_9(img: Image.Image, target_width: int = 1280) -> Image.Image:
    w, h = img.size
    target_ratio = 16.0 / 9.0
    cur_ratio = w / max(1, h)
    if abs(cur_ratio - target_ratio) > 0.03:
        if cur_ratio > target_ratio:
            new_w = int(h * target_ratio)
            left = (w - new_w) // 2
            img = img.crop((left, 0, left + new_w, h))
        else:
            new_h = int(w / target_ratio)
            top = (h - new_h) // 2
            img = img.crop((0, top, w, top + new_h))
    if img.width > target_width:
        target_height = int(round(target_width / target_ratio))
        img = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
    return img


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare thumbnail (.webp) or in-article image (.jpg + .webp).")
    parser.add_argument("--input", required=True, help="Source image file path (PNG/JPG/WEBP)")
    parser.add_argument("--kind", required=True, choices=["thumb", "post"], help="Image asset kind")
    parser.add_argument("--stem", required=True, help="Output filename stem without extension (e.g. thumb-culture-example)")
    args = parser.parse_args()

    src_path = Path(args.input)
    if not src_path.is_absolute():
        src_path = (PROJECT_ROOT / src_path).resolve()
    if not src_path.exists():
        print(f"[ERROR] Input image not found: {src_path}", file=sys.stderr)
        return 1

    stem = Path(args.stem).stem
    if not stem:
        print("[ERROR] Invalid --stem", file=sys.stderr)
        return 1

    with Image.open(src_path) as raw_img:
        rgb_img = fit_16_9(convert_to_rgb(raw_img))

    if args.kind == "thumb":
        THUMB_DIR.mkdir(parents=True, exist_ok=True)
        out_webp = THUMB_DIR / f"{stem}.webp"
        rgb_img.save(out_webp, "WEBP", quality=85, method=6)
        print(f"[OK] Saved thumbnail WebP: {out_webp.relative_to(PROJECT_ROOT)} ({rgb_img.width}x{rgb_img.height})")
    else:
        POST_IMG_DIR.mkdir(parents=True, exist_ok=True)
        out_jpg = POST_IMG_DIR / f"{stem}.jpg"
        out_webp = POST_IMG_DIR / f"{stem}.webp"
        rgb_img.save(out_jpg, "JPEG", quality=88, optimize=True)
        rgb_img.save(out_webp, "WEBP", quality=85, method=6)
        print(f"[OK] Saved post JPG: {out_jpg.relative_to(PROJECT_ROOT)} ({rgb_img.width}x{rgb_img.height})")
        print(f"[OK] Saved post WebP: {out_webp.relative_to(PROJECT_ROOT)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
