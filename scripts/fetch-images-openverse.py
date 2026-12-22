#!/usr/bin/env python3
"""Openverse CC 配图抓取（兜底链路：AI 出图 fetch-images-ai.py 失败时用）。

⚠️ 为什么重写：旧版每个版块只有一个固定关键词，并且**永远取搜索结果第一条**；
Openverse 相关性排序是确定的，于是 Vol.13–29 连续十几期下到同一批照片
（一张 trending-news 被复用 14 期），而且第一名常与版块标题无关
（ai-school 拍到会议室白板、health-medical 拍到楼房外立面）。

现在：
1) 每版块 4 组关键词按**期数轮换**，避免周周同题；
2) 在前 12 条候选里按「标题/标签与关键词的词面重合度」打分，**打乱后取最优**，不再默认第一条；
3) 全局台账去重：往期用过的图片 URL / 文件 md5 一律跳过
   （台账 `assets/images/USED.json` + 各期 `CREDITS.md` 里的来源链接）；
4) 缺图时**禁止从往期目录复制**（那是本次事故的根源；由 scripts/image-dupes.py 把关）。

Usage: fetch-images-openverse.py YYYY-WNN [dest_dir] [--only a,b] [--force]
"""
import argparse
import glob
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import urllib.parse

PROXY = os.environ.get("WHATSUP_PROXY", "http://192.168.1.210:7892")
REPO = "/mnt/projects/whats-up"
LEDGER = os.path.join(REPO, "assets", "images", "USED.json")

# 文件名 -> (版块, 4 组轮换关键词)
QUERY_POOLS = {
    "trending-news": ("🔥 时事热点", [
        "smartphone social media feed screen", "newspaper stack headlines",
        "newsroom tv wall broadcast", "crowd smartphones city night"]),
    "finance-markets": ("🏦 金融宏观", [
        "stock exchange trading floor screens", "financial district skyscrapers",
        "stock market chart display", "central bank building"]),
    "geopolitics": ("🌐 国际政治", [
        "diplomatic summit flags hall", "united nations general assembly",
        "parliament session debating", "leaders signing treaty table"]),
    "ai-school": ("🤖 人工智能", [
        "robot arm artificial intelligence", "data center server aisles",
        "chatbot interface smartphone", "semiconductor chip circuit"]),
    "tech-industry": ("💻 科技产业", [
        "semiconductor wafer cleanroom", "circuit board macro electronics",
        "software developers office screens", "drone robotics laboratory"]),
    "environment-energy": ("🌱 环境能源", [
        "offshore wind turbines", "solar panel array field",
        "electric vehicle charging station", "high voltage transmission lines"]),
    "health-medical": ("🏥 医疗健康", [
        "laboratory scientist microscope", "vaccine vials syringe",
        "hospital corridor equipment", "dna helix genetics"]),
}
ORDER = ["trending-news", "finance-markets", "geopolitics", "ai-school",
         "tech-industry", "environment-energy", "health-medical"]

STOPWORDS = set("the a an and of for in on with new at to".split())


def curl(args, timeout=45):
    return subprocess.run(["curl", "-sS", "-x", PROXY, "-m", str(timeout)] + args,
                          capture_output=True, text=True)


def curl_bin(args, dest, timeout=60):
    return subprocess.run(["curl", "-sS", "-x", PROXY, "-m", str(timeout), "-L", "-o", dest] + args,
                          capture_output=True, text=True)


def pick_image_url(res):
    """Prefer an 800px-wide variant for flickr static URLs, else original."""
    url = res.get("url") or ""
    if "live.staticflickr.com" in url:
        base = re.sub(r"_[a-z]\.(jpg|jpeg|png)$", "", url, flags=re.I)
        m = re.search(r"_([a-z])\.(jpg|jpeg)$", url, re.I)
        if m and m.group(1) not in ("c", "b", "k", "o") and m.group(2).lower() == "jpg":
            return base + "_c.jpg"
    return url


def search(query):
    url = ("https://api.openverse.org/v1/images/?"
           + urllib.parse.urlencode({"q": query, "page_size": 20,
                                     "license_type": "all-cc",
                                     "filetype": "jpg"}))
    r = curl(["-H", "Accept: application/json", url])
    if r.returncode != 0 or not r.stdout.strip():
        return []
    try:
        return json.loads(r.stdout).get("results") or []
    except json.JSONDecodeError:
        return []


def used_urls():
    out = set()
    for cf in glob.glob(os.path.join(REPO, "assets", "images", "*", "CREDITS.md")):
        with open(cf, encoding="utf-8") as f:
            out |= set(re.findall(r"https?://\S+", f.read()))
    try:
        with open(LEDGER, encoding="utf-8") as f:
            for v in json.load(f).values():
                if v.get("url"):
                    out.add(v["url"])
    except (OSError, json.JSONDecodeError):
        pass
    return out


def load_ledger():
    try:
        with open(LEDGER, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_ledger(led):
    with open(LEDGER, "w", encoding="utf-8") as f:
        json.dump(led, f, ensure_ascii=False, indent=1, sort_keys=True)


def score(res, query):
    """标题+标签与关键词的词面重合度，作为最小说明性门槛。"""
    toks = [t for t in re.findall(r"[a-z]{3,}", query.lower()) if t not in STOPWORDS]
    hay = " ".join([str(res.get("title") or "")] +
                   [str(t.get("name") or "") for t in (res.get("tags") or [])]).lower()
    return sum(1 for t in toks if t in hay)


def looks_jpeg(path):
    try:
        with open(path, "rb") as f:
            return f.read(2) == b"\xff\xd8"
    except OSError:
        return False


def md5(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def fetch_one(name, week, dest_dir, rng, ledger, used):
    pool = QUERY_POOLS[name][1]
    start = int(week.split("-W")[1]) % len(pool)
    order = [(i + start) % len(pool) for i in range(len(pool))]
    dest = os.path.join(dest_dir, f"{name}.jpg")
    for qi in order:
        query = pool[qi]
        results = search(query)
        if not results:
            print(f"  [{name}] q='{query}' 无结果")
            continue
        cands = [r for r in results if (r.get("width") or 0) >= 800] or results
        scored = [(score(r, query), r) for r in cands[:12]]
        best = max((s for s, _ in scored), default=0)
        pool_ok = [r for s, r in scored if s >= min(max(1, best), 2)]
        rng.shuffle(pool_ok)
        for res in pool_ok:
            u = pick_image_url(res)
            landing = res.get("foreign_landing_url") or ""
            if not u or u in used or (landing and landing in used):
                continue
            dl = curl_bin([u], dest)
            if dl.returncode != 0 or not os.path.exists(dest) or os.path.getsize(dest) < 5000 or not looks_jpeg(dest):
                if os.path.exists(dest):
                    os.remove(dest)
                continue
            h = md5(dest)
            if h in ledger:
                os.remove(dest)
                print(f"  [{name}] 跳过：与往期同 md5（{ledger[h].get('week')}/{ledger[h].get('file')}）")
                continue
            ledger[h] = {"week": week, "file": name, "url": u, "kind": "openverse"}
            used.add(u)
            if landing:
                used.add(landing)
            print(f"  OK {name}.jpg ({os.path.getsize(dest)} bytes) <- q='{query}' "
                  f"{str(res.get('license')).upper()}{res.get('license_version') or ''} {str(res.get('title'))[:60]}")
            return res
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("week")
    ap.add_argument("dest_dir", nargs="?", default="")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    week = args.week
    dest_dir = args.dest_dir or os.path.join(REPO, "assets", "images", week)
    os.makedirs(dest_dir, exist_ok=True)
    ledger = load_ledger()
    used = used_urls()
    rng = random.Random(f"{week}-openverse")
    only = set(x.strip() for x in args.only.split(",")) if args.only else set(ORDER)

    credits, missing = [], []
    cpath = os.path.join(dest_dir, "CREDITS.md")
    keep = []
    if os.path.exists(cpath):
        with open(cpath, encoding="utf-8") as f:
            keep = [l for l in f.read().splitlines()
                    if l.startswith("- ") and not any(l.startswith(f"- {n}.jpg:") for n in only)]
    for name in ORDER:
        if name not in only:
            continue
        dest = os.path.join(dest_dir, f"{name}.jpg")
        if os.path.exists(dest) and not args.force:
            print(f"[{name}] 已存在，跳过（--force 重下）")
            continue
        print(f"[{name}] 版块={QUERY_POOLS[name][0]}")
        res = fetch_one(name, week, dest_dir, rng, ledger, used)
        if res:
            credits.append(f"- {name}.jpg: \"{res.get('title')}\" by {res.get('creator')} "
                           f"(license: {str(res.get('license')).upper()} {res.get('license_version')}), "
                           f"via Openverse/{res.get('source')}: {res.get('foreign_landing_url')}")
        else:
            missing.append(name)
    if credits or keep:
        with open(cpath, "w", encoding="utf-8") as f:
            f.write(f"# {week} 配图来源\n\n" + "\n".join(keep + credits) + "\n")
    save_ledger(ledger)
    print(("MISSING: " + ", ".join(missing)) if missing else "ALL OK")
    if missing:
        print("→ 补齐后可跑 scripts/fetch-images-commons.py，切勿从往期复制。")


if __name__ == "__main__":
    main()
