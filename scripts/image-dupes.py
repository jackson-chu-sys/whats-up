#!/usr/bin/env python3
"""配图查重与台账。

用法：
    image-dupes.py                # 检查各期 jpg 是否跨期重复（默认只报最近若干期）
    image-dupes.py --all          # 检查全部期
    image-dupes.py --rebuild      # 用磁盘现状重建 assets/images/USED.json（md5 → 期数/文件名）

退出码：0 = 无跨期重复；1 = 发现重复（夜班兜底任务据此重画）。
夜班纪律：**任何一期都不得复制往期图片**（Vol.13–29 即因此 7 张图完全一样）。
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys

REPO = "/mnt/projects/whats-up"
IMGROOT = os.path.join(REPO, "assets", "images")
LEDGER = os.path.join(IMGROOT, "USED.json")
CANON = ["trending-news", "finance-markets", "geopolitics", "ai-school",
         "tech-industry", "environment-energy", "health-medical"]


def md5(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def scan():
    out = collections.defaultdict(dict)
    for week in sorted(os.listdir(IMGROOT), key=lambda w: int(re.search(r"W(\d+)", w).group(1)) if re.search(r"W(\d+)", w) else 0):
        d = os.path.join(IMGROOT, week)
        if not os.path.isdir(d) or not re.match(r"\d{4}-W\d{2}$", week):
            continue
        for fn in os.listdir(d):
            if fn.lower().endswith((".jpg", ".jpeg", ".png")):
                out[week][os.path.splitext(fn)[0]] = md5(os.path.join(d, fn))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--recent", type=int, default=10)
    ap.add_argument("--week", default="", help="只检查这一期（夜班闸门用法）：与任意往期撞图即退出码 1")
    args = ap.parse_args()

    weeks = scan()
    if args.rebuild:
        led = {}
        for w, m in weeks.items():
            for n, h in m.items():
                led.setdefault(h, {"week": w, "file": n, "kind": "legacy"})
        with open(LEDGER, "w", encoding="utf-8") as f:
            json.dump(led, f, ensure_ascii=False, indent=1, sort_keys=True)
        print(f"USED.json rebuilt: {len(led)} unique images from {len(weeks)} weeks")
        return

    byhash = collections.defaultdict(list)
    for w, m in weeks.items():
        for n, h in m.items():
            byhash[h].append((w, n))

    if args.week:
        mine = weeks.get(args.week)
        if not mine:
            print(f"FAIL: 找不到 {args.week} 的配图目录")
            sys.exit(1)
        if len(mine) < 7:
            print(f"FAIL: {args.week} 只有 {len(mine)} 张图（应 7 张）：{sorted(mine)}")
            sys.exit(1)
        clashes = []
        for n, h in sorted(mine.items()):
            others = [f"{w}/{f}" for w, f in byhash[h] if w != args.week]
            same = [f"{w}/{f}" for w, f in byhash[h] if w == args.week and f != n]
            if others or same:
                clashes.append((n, others[:4], same))
        if clashes:
            print(f"FAIL: {args.week} 有 {len(clashes)} 张图与别期相同，必须重画：")
            for n, others, same in clashes:
                print(f"  {n}.jpg 撞 {others}" + ("（本期内部也重复）" if same else ""))
            sys.exit(1)
        print(f"OK: {args.week} 7 张配图彼此唯一、且与全部往期不重复")
        return

    dup = {h: v for h, v in byhash.items() if len(v) > 1}
    if not dup:
        print("OK: 各期配图无跨期重复")
        return

    ordered = sorted(weeks)
    focus = set(ordered[-args.recent:]) if not args.all else set(ordered)
    hits = []
    for h, v in sorted(dup.items(), key=lambda x: -len(x[1])):
        if focus & set(w for w, _ in v):
            hits.append((h, v))
    print(f"发现 {len(dup)} 组跨期重复图片（近 {args.recent} 期相关 {len(hits)} 组）：")
    for h, v in hits[:20]:
        print(f"  {h[:8]} x{len(v)}: " + ", ".join(f"{w}/{n}" for w, n in v))
    bad_weeks = sorted({w for _, v in hits for w, _ in v} & focus,
                       key=lambda w: int(w.split('-W')[1]))
    print("待重画：" + ", ".join(bad_weeks) if bad_weeks else "近几期无重复")
    sys.exit(1)


if __name__ == "__main__":
    main()
