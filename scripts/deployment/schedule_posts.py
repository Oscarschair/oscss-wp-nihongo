#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
指定した記事 Markdown (content/posts/*.md) を検証し、
サムネイル(.webp)・本文挿入画像(.jpg/.webp)を SFTP 転送した上で
WordPress 本番へ予約投稿 (post_status = 'future') として登録する汎用スクリプト。
※ 公開済み記事 (publish) の上書きおよび即時公開は安全装置により禁止。
"""

import argparse
import base64
import datetime
import json
import os
import re
import sys
from pathlib import Path
import paramiko

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.core.gutenberg_parser import parse_markdown_to_gutenberg_full
from scripts.core.verify_post_markdown import verify_markdown

JST = datetime.timezone(datetime.timedelta(hours=9))


def load_env() -> dict:
    env = {}
    deploy_env = PROJECT_ROOT / ".env.deploy"
    if not deploy_env.exists():
        raise FileNotFoundError(f".env.deploy が見つかりません: {deploy_env}")
    for line in deploy_env.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip("'").strip('"')
    return env


def build_payload(md_paths: list[Path]) -> tuple[list[dict], set[str], set[str]]:
    payload = []
    thumbs = set()
    post_imgs = set()
    now_jst = datetime.datetime.now(JST)

    for md_path in md_paths:
        errs, _ = verify_markdown(md_path)
        if errs:
            raise RuntimeError(f"記事検証不合格 ({md_path}):\n  - " + "\n  - ".join(errs))

        raw = md_path.read_text(encoding="utf-8")
        fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.DOTALL)
        fm_text, body_text = fm_match.group(1), fm_match.group(2)

        slug = re.search(r'^slug:\s*["\']?(.*?)["\']?$', fm_text, re.M).group(1).strip()
        title_raw = re.search(r'^title:\s*["\']?(.*?)["\']?$', fm_text, re.M).group(1).strip()
        clean_title = re.sub(r"<[^>]+>", "", title_raw)
        desc = re.search(r'^description:\s*["\']?(.*?)["\']?$', fm_text, re.M).group(1).strip()
        date_str = re.search(r'^date:\s*["\']?(.*?)["\']?$', fm_text, re.M).group(1).strip()

        m_date = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})", date_str)
        post_dt = datetime.datetime.strptime(
            f"{m_date.group(1)} {m_date.group(2)}", "%Y-%m-%d %H:%M:%S"
        ).replace(tzinfo=JST)
        if post_dt <= now_jst:
            raise RuntimeError(f"予約日時が現在時刻以降ではありません ({md_path.name}): {post_dt.isoformat()}")

        categories = []
        c_list = re.findall(r"categories:\s*\n((?:\s*-\s*.*?\n)+)", fm_text)
        if c_list:
            for line in c_list[0].strip().splitlines():
                val = re.sub(r'^\s*-\s*["\']?', "", line).rstrip("\"', ")
                if val:
                    categories.append(val)

        tags = []
        t_list = re.findall(r"tags:\s*\n((?:\s*-\s*.*?\n)+)", fm_text)
        if t_list:
            for line in t_list[0].strip().splitlines():
                val = re.sub(r'^\s*-\s*["\']?', "", line).rstrip("\"', ")
                if val:
                    tags.append(val)

        j_match = re.search(r'^jlpt:\s*["\']?(.*?)["\']?$', fm_text, re.M)
        jlpt = j_match.group(1).strip() if j_match else "N2"

        th_match = re.search(r'^thumbnail:\s*["\']?(.*?)["\']?$', fm_text, re.M)
        thumb_file = os.path.basename(th_match.group(1).strip())
        thumbs.add(thumb_file)

        for im_m in re.finditer(r"!\[.*?\]\((assets/images/posts/[^)]+)\)", body_text):
            img_name = os.path.basename(im_m.group(1))
            post_imgs.add(img_name)
            webp_pair = Path(img_name).stem + ".webp"
            if (PROJECT_ROOT / "assets" / "images" / "posts" / webp_pair).exists():
                post_imgs.add(webp_pair)

        gutenberg_html = parse_markdown_to_gutenberg_full(str(md_path))
        payload.append(
            {
                "slug": slug,
                "post_title": clean_title,
                "post_content": gutenberg_html,
                "post_excerpt": desc,
                "post_date": f"{m_date.group(1)} {m_date.group(2)}",
                "categories": categories,
                "tags": tags,
                "thumb_file": thumb_file,
                "jlpt": jlpt,
            }
        )

    return payload, thumbs, post_imgs


def execute_schedule(payload: list[dict], thumbs: set[str], post_imgs: set[str], execute: bool) -> int:
    print(f"予約対象: {len(payload)} 件 | サムネ: {len(thumbs)} 枚 | 本文画像: {len(post_imgs)} 枚")
    for item in payload:
        print(f"  - [{item['post_date']}] {item['slug']} ({','.join(item['categories'])})")

    if not execute:
        print("[DRY-RUN] 検証完了（--execute 未指定のため本番反映は実行しません）。")
        return 0

    env = load_env()
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(
        hostname=env["SSH_HOST"],
        port=int(env.get("SSH_PORT", 2222)),
        username=env["SSH_USER"],
        password=env["SSH_PASS"],
        look_for_keys=False,
        allow_agent=False,
        timeout=30,
    )
    sftp = ssh.open_sftp()

    remote_theme_base = "web/nihongo.oscarchair.jp/wp-content/themes/oscss-wp-nihongo"
    for t_file in sorted(thumbs):
        local_t = PROJECT_ROOT / "assets" / "images" / "thumbnails" / t_file
        sftp.put(str(local_t), f"{remote_theme_base}/assets/images/thumbnails/{t_file}")
        print(f"  [THUMB SFTP OK] {t_file}")

    for p_file in sorted(post_imgs):
        local_p = PROJECT_ROOT / "assets" / "images" / "posts" / p_file
        sftp.put(str(local_p), f"{remote_theme_base}/assets/images/posts/{p_file}")
        print(f"  [POST IMG SFTP OK] {p_file}")

    payload_b64 = base64.b64encode(json.dumps(payload, ensure_ascii=False).encode("utf-8")).decode("ascii")
    php_script = f"""<?php
define('WP_USE_THEMES', false);
require(getenv('HOME') . '/web/nihongo.oscarchair.jp/wp-load.php');
require_once(ABSPATH . 'wp-admin/includes/image.php');

$data = json_decode(base64_decode('{payload_b64}'), true);
if (!$data) {{
    echo "ERROR: Failed to decode payload\\n";
    exit(1);
}}

$theme_thumb_dir = getenv('HOME') . '/web/nihongo.oscarchair.jp/wp-content/themes/oscss-wp-nihongo/assets/images/thumbnails/';
$upload_dir = wp_upload_dir();

foreach ($data as $item) {{
    $slug = $item['slug'];
    $post_date = $item['post_date'];
    $timestamp = strtotime($post_date) - (9 * 3600);
    $post_date_gmt = gmdate('Y-m-d H:i:s', $timestamp);

    $existing = get_posts(array(
        'name'        => $slug,
        'post_type'   => 'post',
        'post_status' => 'any',
        'numberposts' => 1
    ));

    if (!empty($existing) && $existing[0]->post_status === 'publish') {{
        echo "[BLOCK] Already published post cannot be overwritten: " . $slug . "\\n";
        continue;
    }}

    $post_arr = array(
        'post_title'    => $item['post_title'],
        'post_content'  => $item['post_content'],
        'post_excerpt'  => $item['post_excerpt'],
        'post_status'   => 'future',
        'post_name'     => $slug,
        'post_type'     => 'post',
        'post_date'     => $post_date,
        'post_date_gmt' => $post_date_gmt,
    );

    if (!empty($existing)) {{
        $post_id = $existing[0]->ID;
        $post_arr['ID'] = $post_id;
        $res = wp_update_post($post_arr, true);
        $action = "UPDATED";
    }} else {{
        $res = wp_insert_post($post_arr, true);
        $post_id = is_wp_error($res) ? 0 : $res;
        $action = "INSERTED";
        if ($post_id > 0) {{
            update_post_meta($post_id, '_oscss_post_views', 0);
        }}
    }}

    if (is_wp_error($res)) {{
        echo "[ERROR] " . $slug . ": " . $res->get_error_message() . "\\n";
        continue;
    }}

    $cat_ids = array();
    foreach ($item['categories'] as $cat_name) {{
        $term = get_term_by('name', $cat_name, 'category');
        if ($term) $cat_ids[] = $term->term_id;
    }}
    if (!empty($cat_ids)) wp_set_post_categories($post_id, $cat_ids);
    if (!empty($item['tags'])) wp_set_post_tags($post_id, $item['tags']);
    if (!empty($item['jlpt'])) update_post_meta($post_id, 'jlpt_level', $item['jlpt']);

    $thumb_file = $item['thumb_file'];
    if (!empty($thumb_file)) {{
        $src = $theme_thumb_dir . $thumb_file;
        if (file_exists($src)) {{
            $dest_file = $upload_dir['path'] . '/' . $thumb_file;
            copy($src, $dest_file);
            $atts = get_posts(array(
                'post_type'   => 'attachment',
                'meta_key'    => '_wp_attached_file',
                'meta_value'  => ltrim($upload_dir['subdir'], '/') . '/' . $thumb_file,
                'numberposts' => 1
            ));
            if (!empty($atts)) {{
                $att_id = $atts[0]->ID;
            }} else {{
                $filetype = wp_check_filetype($thumb_file, null);
                $attachment = array(
                    'guid'           => $upload_dir['url'] . '/' . $thumb_file,
                    'post_mime_type' => $filetype['type'],
                    'post_title'     => preg_replace('/\\.[^.]+$/', '', $thumb_file),
                    'post_content'   => '',
                    'post_status'    => 'inherit'
                );
                $att_id = wp_insert_attachment($attachment, $dest_file, $post_id);
            }}
            $attach_data = wp_generate_attachment_metadata($att_id, $dest_file);
            wp_update_attachment_metadata($att_id, $attach_data);
            set_post_thumbnail($post_id, $att_id);
        }}
    }}

    $p = get_post($post_id);
    echo "[" . $action . "] ID: " . $post_id . " | Date: " . $p->post_date . " | Status: " . $p->post_status . " | " . $slug . "\\n";
}}

if (defined('LSCWP_V')) {{
    do_action('litespeed_purge_all');
    echo "LiteSpeed Cache Purged All.\\n";
}}
"""

    remote_runner = f"temp_schedule_{int(datetime.datetime.now().timestamp())}.php"
    with sftp.open(remote_runner, "w") as f:
        f.write(php_script)

    stdin, stdout, stderr = ssh.exec_command(f"/usr/local/php/8.3/bin/php {remote_runner}")
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    print(out)
    if err:
        print("[STDERR]", err, file=sys.stderr)

    sftp.remove(remote_runner)
    sftp.close()
    ssh.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and schedule oscss-wp-nihongo posts to WordPress (future only).")
    parser.add_argument("--files", nargs="+", required=True, help="Markdown files under content/posts/")
    parser.add_argument("--execute", action="store_true", help="Actually upload images and schedule posts to WordPress")
    args = parser.parse_args()

    md_paths = []
    for f in args.files:
        p = Path(f)
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        md_paths.append(p)

    payload, thumbs, post_imgs = build_payload(md_paths)
    return execute_schedule(payload, thumbs, post_imgs, execute=args.execute)


if __name__ == "__main__":
    sys.exit(main())
