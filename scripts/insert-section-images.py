#!/usr/bin/env python3
"""把版块配图插回中文版正文（`_posts/zh/*.md` 与 `issues/YYYY-WNN/index.cn.md`）。

背景：Vol.13 起阶段二只把 7 张图写进英文版，中文版发布页一张图都没有；
本脚本按版块头（🔥🏦🌐🤖💻🌱🏥）在其后插入 `![配图](…/assets/images/YYYY-WNN/<file>.jpg)`，
与 Vol.02–12 的版式一致。幂等：该版块头下面已有 `![` 就跳过。

Usage:
    insert-section-images.py YYYY-WNN [YYYY-WNN ...]        # 预览
    insert-section-images.py YYYY-WNN --apply                # 写盘
"""
import argparse
import glob
import os
import re
import sys

REPO = "/mnt/projects/whats-up"
SITE = "https://jackson-chu-sys.github.io/whats-up"
EMOJI_FILE = [
    ("🔥", "trending-news"),
    ("🏦", "finance-markets"),
    ("🌐", "geopolitics"),
    ("🤖", "ai-school"),
    ("💻", "tech-industry"),
    ("🌱", "environment-energy"),
    ("🏥", "health-medical"),
]


def week_from_post(path):
    """优先用同目录/同名 EN 发布页里已有的 assets/images/YYYY-WNN 引用反推期数。"""
    en = path.replace("/zh/", "/en/")
    for cand in (en, path):
        try:
            with open(cand, encoding="utf-8") as f:
                m = re.search(r"assets/images/(\d{4}-W\d{2})/", f.read())
                if m:
                    return m.group(1)
        except OSError:
            continue
    return None


def process(path, week, apply):
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    out, added, skipped = [], 0, 0
    for i, line in enumerate(lines):
        out.append(line)
        h = re.match(r"^(##)\s+(\S)", line)
        if not h:
            continue
        emo = h.group(2)
        fname = next((f for e, f in EMOJI_FILE if e == emo), None)
        if not fname:
            continue
        ahead = "\n".join(lines[i + 1:i + 5])
        if "assets/images" in ahead or re.match(r"^\s*!\[", lines[i + 1] if i + 1 < len(lines) else ""):
            skipped += 1
            continue
        out.append("")
        out.append(f"![配图]({SITE}/assets/images/{week}/{fname}.jpg)")
        added += 1
    if apply and added:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(out))
    return added, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("weeks", nargs="+")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    for week in args.weeks:
        targets = []
        hits = glob.glob(os.path.join(REPO, "_posts", "en", f"*vol*.md"))
        en_match = [p for p in hits if f"assets/images/{week}/" in open(p, encoding="utf-8").read()]
        for en in en_match:
            targets.append(os.path.join(REPO, "_posts", "zh", os.path.basename(en)))
        targets.append(os.path.join(REPO, "issues", week, "index.cn.md"))
        print(f"== {week}")
        for t in targets:
            if not os.path.exists(t):
                print(f"   (缺文件 {os.path.relpath(t, REPO)})")
                continue
            added, skipped = process(t, week, args.apply)
            print(f"   {os.path.relpath(t, REPO)}: 插入 {added} 处，已有 {skipped} 处")
    if not args.apply:
        print("(预览模式，加 --apply 写盘)")


if __name__ == "__main__":
    main()
