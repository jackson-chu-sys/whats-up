#!/usr/bin/env python3
"""Generate README.md from the actual published archive.

Why: the README is this repo's landing page. Keeping the issue index
machine-generated means it can never drift from what is really published
(no hand-typed dates, no dead links). Run from the repo root:

    python3 scripts/gen-readme.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "_posts"
SITE = "https://jackson-chu-sys.github.io/whats-up"

FM_TITLE = re.compile(r'^title:\s*"?(.*?)"?\s*$', re.M)
FM_PERMALINK = re.compile(r"^permalink:\s*(\S+)\s*$", re.M)
FM_DATE = re.compile(r"^date:\s*(\d{4}-\d{2}-\d{2})", re.M)


def collect(lang: str) -> dict[int, dict[str, str]]:
    out: dict[int, dict[str, str]] = {}
    for path in sorted((POSTS / lang).glob("*.md")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        head = text.split("---")[1] if text.startswith("---") and text.count("---") >= 2 else text
        vol = re.search(r"vol(\d+)", path.stem)
        if not vol:
            continue
        num = int(vol.group(1))
        rec = out.setdefault(num, {})
        if m := FM_PERMALINK.search(head):
            rec[f"url_{lang}"] = SITE + m.group(1) if m.group(1).startswith("/") else SITE + "/" + m.group(1)
        if lang == "zh":
            if m := FM_TITLE.search(head):
                rec["title"] = m.group(1).replace("🟣 ", "").strip()
            if m := FM_DATE.search(head):
                rec["date"] = m.group(1)
    return out


def main() -> int:
    merged: dict[int, dict[str, str]] = {}
    for lang in ("zh", "en"):
        for num, rec in collect(lang).items():
            merged.setdefault(num, {}).update(rec)

    latest = max(merged) if merged else 0
    rows = []
    for num in sorted(merged, reverse=True):
        rec = merged[num]
        date = rec.get("date", "")
        span = ""
        if m := re.search(r"(\d{4}\.\d{2}\.\d{2}[–-]\d{2}\.\d{2})", rec.get("title", "")):
            span = m.group(1).replace("-", "–")
        cn = f"[中文]({rec['url_zh']})" if rec.get("url_zh") else "—"
        en = f"[EN]({rec['url_en']})" if rec.get("url_en") else "—"
        rows.append(f"| Vol.{num} | {date} | {span or '—'} | {cn} | {en} |")

    archive = "\n".join(rows) if rows else "| — | 尚未发布 | — | — | — |"

    readme = f"""# 🟣 what's Up! — 全球热点信息周刊 / Global Weekly Digest

> 每周一早上，用七分钟看懂过去七天世界发生了什么。
> A bilingual (Chinese / English) digest of the past seven days, published every Monday.

**🌐 Read it**: [{SITE.replace('https://', '')}]({SITE}) · **Archive**: {len(merged)} issues, latest Vol.{latest}

What this is: **23 items per issue across 7 desks** — trending social topics, finance & macro,
international politics, AI, tech industry, environment & energy, health. Every item carries
**at least two links to the original sources**, so you can check the claim instead of trusting it.
Nothing here is written to persuade you of anything.

---

## Desks 板块

| | Desk | 覆盖 |
|---|------|------|
| 🔥 | Trending / 时事热点 | Platform-native heat: Weibo, X, Reddit, Xiaohongshu, Google Trends (≥4 platforms per issue, each item labelled) |
| 🏦 | Finance & Macro / 金融宏观 | Markets, central banks, crypto |
| 🌐 | International / 国际政治 | Geopolitics, diplomacy, elections |
| 🤖 | AI Frontier / 人工智能 | Models, deployment, governance |
| 💻 | Tech Industry / 科技产业 | Big tech, open source, engineering trends |
| 🌱 | Environment & Energy / 环境能源 | Climate, transition, carbon markets |
| 🏥 | Health & Medicine / 医疗健康 | Research, public health, mental health |

## The pipeline 这套周刊是怎么造出来的

This repository is not just an archive — it is the **production line**, and the whole
weekly cycle runs unattended on a home NAS:

```
Sun 23:00  1A  pull platform hot-lists + verify news sources  -> issues/YYYY-WNN/index.cn.md
Sun 23:45  1B  7 CC-licensed cover images + index pages       -> commit
Mon 00:45  2   English edition + Jekyll post + social copy    -> push -> GitHub Pages
Mon 01:45  audit  deliverable check, patch whatever is missing
```

Editorial rules that the pipeline enforces by itself:

- **Link fidelity** — URLs are copied verbatim from search results; a fabricated or prettified
  URL is treated as a defect for the whole issue. Every date-path URL is re-verified
  (`/2026/12/04/` vs `/2026-12-04/` — the two forms are not interchangeable, and which one is
  live differs per site).
- **Numbers are computed, never narrated** — figures come from the cited source, and a rolling
  figure is rewritten when a later report supersedes it.
- **Uncertainty is labelled** — a source that cannot be fetched from here is marked
  「来源待核 / source unverified」 instead of being quietly deleted.
- **Bilingual symmetry check** — the English edition must contain every URL of the Chinese draft;
  the build fails on a zero-diff mismatch.

## Scripts

| Command | What it does |
|---------|--------------|
| `./scripts/publish.sh` | Push and trigger the Pages build |
| `./scripts/gen-xiaohongshu.sh 2026-W51` | Xiaohongshu post from the Chinese draft |
| `./scripts/gen-linkedin.sh 2026-W51` | LinkedIn post from the English draft |
| `./scripts/fetch-images-openverse.py 2026-W51` | CC-licensed cover images + CREDITS.md |
| `./scripts/gen-readme.py` | Regenerate this README from `_posts/` (this archive table is generated, not typed) |

## Archive 全部期刊

| Vol. | Published | Coverage | 中文 | English |
|------|-----------|----------|------|---------|
{archive}

## Repository layout

```
whats-up/
├── _posts/zh|en/   ← published issues (Jekyll frontmatter, permalink per issue)
├── issues/         ← working drafts: index.cn.md / index.en.md / social.md
├── assets/images/  ← per-issue cover images + CREDITS.md
├── templates/      ← issue template
└── scripts/        ← the pipeline above
```

## License & credit

Editorial text is © the what's Up! team — ask about reuse via an Issue rather than assuming it is free
to copy. Cover images are third-party works under their own Creative Commons terms, listed per issue in
`assets/images/YYYY-WNN/CREDITS.md`. Source articles belong to their publishers; this digest links to
them and does not republish them.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"README.md written: {len(readme)} chars, {len(merged)} issues indexed, latest Vol.{latest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
