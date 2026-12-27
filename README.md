# 🟣 what's Up! — 全球热点信息周刊 / Global Weekly Digest

> 每周一早上，用七分钟看懂过去七天世界发生了什么。
> A bilingual (Chinese / English) digest of the past seven days, published every Monday.

**🌐 Read it**: [jackson-chu-sys.github.io/whats-up](https://jackson-chu-sys.github.io/whats-up) · **Archive**: 29 issues, latest Vol.30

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
| Vol.30 | 2026-12-28 | 2026.12.21–12.27 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-12-28-vol30.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-12-28-vol30.html) |
| Vol.29 | 2026-12-21 | 2026.12.14–12.20 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-12-21-vol29.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-12-21-vol29.html) |
| Vol.28 | 2026-12-14 | 2026.12.07–12.13 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-12-14-vol28.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-12-14-vol28.html) |
| Vol.27 | 2026-12-07 | 2026.11.30–12.06 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-12-07-vol27.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-12-07-vol27.html) |
| Vol.26 | 2026-11-30 | 2026.11.23–11.29 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-11-30-vol26.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-11-30-vol26.html) |
| Vol.25 | 2026-11-23 | 2026.11.16–11.22 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-11-23-vol25.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-11-23-vol25.html) |
| Vol.24 | 2026-11-16 | 2026.11.09–11.15 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-11-16-vol24.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-11-16-vol24.html) |
| Vol.23 | 2026-11-09 | 2026.11.02–11.08 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-11-09-vol23.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-11-09-vol23.html) |
| Vol.22 | 2026-11-02 | 2026.10.26–11.01 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-11-02-vol22.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-11-02-vol22.html) |
| Vol.21 | 2026-10-26 | 2026.10.19–10.25 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-10-26-vol21.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-10-26-vol21.html) |
| Vol.20 | 2026-10-19 | 2026.10.12–10.18 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-10-19-vol20.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-10-19-vol20.html) |
| Vol.19 | 2026-10-12 | 2026.10.05–10.11 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-10-12-vol19.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-10-12-vol19.html) |
| Vol.18 | 2026-10-05 | 2026.09.28–10.04 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-10-05-vol18.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-10-05-vol18.html) |
| Vol.17 | 2026-09-28 | 2026.09.21–09.27 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-09-28-vol17.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-09-28-vol17.html) |
| Vol.16 | 2026-09-21 | 2026.09.14–09.20 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-09-21-vol16.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-09-21-vol16.html) |
| Vol.15 | 2026-09-14 | 2026.09.07–09.13 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-09-14-vol15.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-09-14-vol15.html) |
| Vol.14 | 2026-09-07 | 2026.08.31–09.06 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-09-07-vol14.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-09-07-vol14.html) |
| Vol.13 | 2026-08-31 | 2026.08.24–08.30 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-08-31-vol13.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-08-31-vol13.html) |
| Vol.12 | 2026-08-24 | 2026.08.17–08.23 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-08-24-vol12.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-08-24-vol12.html) |
| Vol.11 | 2026-08-17 | 2026.08.10–08.16 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-08-17-vol11.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-08-17-vol11.html) |
| Vol.10 | 2026-08-11 | 2026.08.03–08.09 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-08-11-vol10.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-08-11-vol10.html) |
| Vol.9 | 2026-08-03 | 2026.07.27–08.02 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-08-03-vol09.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-08-03-vol09.html) |
| Vol.8 | 2026-07-27 | 2026.07.20–07.26 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-07-27-vol08.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-07-27-vol08.html) |
| Vol.7 | 2026-07-19 | 2026.07.13–07.19 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-07-19-vol07.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-07-19-vol07.html) |
| Vol.6 | 2026-07-12 | 2026.07.06–07.12 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-07-12-vol06.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-07-12-vol06.html) |
| Vol.5 | 2026-07-06 | 2026.06.29–07.05 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-07-06-vol05.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-07-06-vol05.html) |
| Vol.4 | 2026-06-29 | 2026.06.22–06.28 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-06-29-vol04.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-06-29-vol04.html) |
| Vol.3 | 2026-06-22 | 2026.06.15–06.21 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-06-22-vol03.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-06-22-vol03.html) |
| Vol.2 | 2026-06-14 | 2026.06.08–06.14 | [中文](https://jackson-chu-sys.github.io/whats-up/zh/2026-06-14-vol02.html) | [EN](https://jackson-chu-sys.github.io/whats-up/en/2026-06-14-vol02.html) |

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
