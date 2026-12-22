#!/usr/bin/env python3
"""按版块 + 按本期内容生成配图（阿里云百炼 wan2.7-image）。

为什么用它：`fetch-images-openverse.py` 对固定关键词取第一条命中，Openverse 相关性排序
是确定的，导致 2026-09 起连续十几期取到同一批照片（Vol.13–29 的 7 张图 md5 完全相同），
而且命中结果与版块标题不相干（ai-school 拍到会议室白板、health-medical 拍到楼房外立面）。
本脚本按「版块语义 + 本期条目标题」出提示词，每期每版块一张独立插画：
既保证不再重复，也保证画面对得上版块标题。

Usage:
    fetch-images-ai.py YYYY-WNN [--only name,name] [--force] [--jobs 3] [--keep-tmp]

前提：PATH 上有 `bl`（/opt/data/npm-global/bin/bl），profile `token-plan` 已鉴权；
key 与 Hermes provider 同一个 ALIBABA_TOKEN_PLAN_API_KEY。计费 0.2 元/张（7 张 ≈ 1.4 元）。

失败不阻塞：单张失败重试 1 次，仍失败则该版块列入 MISSING 并交给
fetch-images-openverse.py 兜底（脚本退出码 0，除非 7 张全失败）。
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor

REPO = "/mnt/projects/whats-up"
BL = os.environ.get("BL_BIN", "/opt/data/npm-global/bin/bl")
IMAGE_MODEL = "wan2.7-image"
SIZE = "1536*1024"          # 3:2 横图，适配版块头图
MAX_W = 1200                # 落库缩放宽度（站点原图多为 1024–1280）
JPEG_Q = 86

# (文件名, 版块 emoji, 版块名, 通用视觉母题, 硬性主体要求)
# 硬性主体：12-22 QC 结论——只写「本期事件」会让画面跑题（时事热点画成雪景大桥），
# 且 AI 与科技产业容易都画成芯片。故每版块锁定一个一眼可辨的主体。
SECTIONS = [
    ("trending-news", "🔥", "时事热点",
     "社交媒体热榜场景：多部手机屏幕亮起的瀑布流信息、话题标签气泡、上升曲线与人群剪影",
     "画面主体必须是数部竖屏手机并列的社媒信息流：卡片式条目配点赞爱心、评论、转发图标与话题标签气泡，"
     "配上升的火焰或排行榜箭头；禁止画成监控大屏/仪表台/雷达图/多联显示器墙（界面里只有色块与图标，不得有可读文字），"
     "本期事件只能作为屏幕中的示意画面"),
    ("finance-markets", "🏦", "金融与宏观经济",
     "金融市场场景：交易大厅屏幕墙、K 线与指数曲线、央行大楼/硬币与纸币、债券收益率曲线",
     "画面主体必须是行情屏/曲线图或金融建筑，不得出现手机信息流界面"),
    ("geopolitics", "🌐", "国际政治",
     "国际地缘场景：国旗林立的会议厅、圆桌与同传耳机、谈判桌与地图、议会穹顶与记者群",
     "画面主体必须是国旗、会议厅/谈判桌或议会建筑之一，不得出现芯片、电路或机械臂"),
    ("ai-school", "🤖", "人工智能",
     "人工智能场景：机械臂与神经网络节点图、聊天机器人对话气泡、机器视觉镜头",
     "画面主体必须是机械臂、人形/工业机器人或神经网络节点连线，禁止只画芯片或电路板（那是科技产业版块）"),
    ("tech-industry", "💻", "科技产业",
     "科技产业场景：半导体无尘车间、服务器机架、开发者多屏工位、无人机与硬件产品阵列",
     "画面主体必须是晶圆/无尘服车间、服务器机架或硬件产品，色调偏冷银，禁止画神经网络连线与机械臂（那是人工智能版块）"),
    ("environment-energy", "🌱", "环境与能源",
     "环境能源场景：海上/陆上风机、光伏矩阵、特高压输电塔与储能柜、干裂河床与森林大火",
     "画面主体必须是风机/光伏/输电/储能等能源设施或极端天气地貌"),
    ("health-medical", "🏥", "医疗健康",
     "医疗健康场景：显微镜与移液枪、疫苗瓶与注射器、基因双螺旋、医院影像设备与病房灯光",
     "画面主体必须是医疗器械/药品/实验室器材或医院空间，不得出现芯片、电路或会议室"),
]

STYLE = ("现代编辑插画，扁平矢量叠加细腻渐变与微弱光晕，冷暖对比色调，横向构图，"
         "一个明确可辨的主体占据画面左侧约三分之二、右侧适度留白，"
         "画面铺满画布、四角不得出现纯白或纯灰色空白条，不得出现画框、边框、投影边、"
         "不得用抽象光斑或粒子当主体，构图干净专业，适合新闻周刊版块头图。"
         "画面中不得出现任何文字、字母、数字、标点、logo、品牌标识、二维码，"
         "不得出现可辨认的真实人物面孔或名人肖像。")
NEG = "文字,字母,数字,标点,水印,logo,商标,品牌标识,二维码,人脸特写,名人肖像,模糊,低分辨率,噪点,变形"

ENV = dict(os.environ)
ENV.setdefault("PATH", "/opt/data/npm-global/bin")
ENV["PATH"] = "/opt/data/npm-global/bin:" + ENV["PATH"]
# bl 的 profile 在 $HOME/.bailian/config.json（本机 = /opt/data/home/.bailian），
# 会话里 HOME 若被改成别处会直接报「no API key」→ 显式锁定到能读到 config.json 的那个 HOME。
for _h in (os.environ.get("HOME", ""), "/opt/data/home", "/opt/data"):
    if _h and os.path.exists(os.path.join(_h, ".bailian", "config.json")):
        ENV["HOME"] = _h
        break
for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy"):
    ENV.pop(k, None)  # dashscope/aliyuncs 直连，走代理会 TLS 失败


def repo_env_key(name):
    """把 .env 里的 key 灌进子进程环境（cron 会话不一定导出）。"""
    if os.environ.get(name):
        return
    for path in ("/opt/data/.env", os.path.expanduser("~/.env")):
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.startswith(name + "="):
                        ENV[name] = line.split("=", 1)[1].strip().strip('"').strip("'")
                        return
        except OSError:
            continue


def run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=ENV)


def clean(out):
    return "\n".join(l for l in out.splitlines()
                     if "UNDICI" not in l and "trace-warnings" not in l
                     and "Update available" not in l and '"current_version"' not in l)


def week_no(week):
    return int(re.search(r"W(\d+)", week).group(1))


def read_section_items(week):
    """从本期中文初稿取每版块条目标题，喂给模型当画面线索。"""
    src = os.path.join(REPO, "issues", week, "index.cn.md")
    items = {name: [] for name, _, _, _, _ in SECTIONS}
    if not os.path.exists(src):
        return items
    cur = None
    with open(src, encoding="utf-8") as f:
        for line in f:
            h = re.match(r"^#{2,3}\s+(.*)$", line)
            if not h:
                continue
            text = h.group(1).strip()
            if line.startswith("## "):
                cur = next((n for n, emo, _, _, _ in SECTIONS if emo in text), None)
            elif cur and len(items[cur]) < 5:
                items[cur].append(re.sub(r"^\S*\s*", "", text)[:80])
    return items


def gen_scenes(week, items):
    """让模型把本期条目翻译成 7 个互不相同的具体画面。失败返回 None（用通用母题）。"""
    brief = {n: items.get(n, []) for n, _, _, _, _ in SECTIONS}
    sys_prompt = "你是新闻周刊的美术编辑，只输出 JSON。"
    user = (
        "为「what's Up! 全球热点信息周刊」本期（%s）设计 7 张版块配图。\n"
        "下面是每个版块本期的真实条目标题：\n%s\n"
        "请为每个版块写一个**具体可见的画面**（中文 40–70 字）。铁律："
        "①画面主体必须是该版块本身的标志性场景（见上面版块顺序与常识），让人一眼认出是哪个版块；"
        "②本期事件只能作为次要线索/背景氛围出现（例如体现在屏幕里、地图上、光线色调里），不得反客为主；"
        "③七个版块彼此构图与色调差异明显，尤其「人工智能」用机械臂/神经网络、「科技产业」用晶圆车间/服务器机架，不得都画成芯片。"
        "④**禁止出现任何专有名词**：人名、职位、公司名、品牌、国家/城市/机构名、军队与政党名一律不写，"
        "改用通用可视物代替（例：某国领导人会谈 → 两国代表隔着长桌对坐）；"
        "禁止出现文字、字母、数字、logo、品牌、可辨认的真实人物面孔。\n"
        '严格输出 JSON：{"trending-news":"...","finance-markets":"...","geopolitics":"...",'
        '"ai-school":"...","tech-industry":"...","environment-energy":"...","health-medical":"..."}'
        % (week, json.dumps(brief, ensure_ascii=False, indent=1))
    )
    r = run([BL, "text", "chat", "--system", sys_prompt, "--message", user,
             "--enable-search", "false", "--enable-thinking", "false",
             "--temperature", "0.9", "--max-tokens", "1600",
             "--no-stream", "--timeout", "110", "--biz-from", "whats-up"], timeout=170)
    if r.returncode != 0:
        print(f"  scene brief 生成失败: {clean(r.stdout + r.stderr)[-300:]}")
        return None
    txt = clean(r.stdout)
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    return {k: flatten_scene(v) for k, v in data.items()}


def flatten_scene(v):
    """模型可能回字符串，也可能回 [{title,visual}, ...] / {scene:...}，统一压成一句画面描述。"""
    if isinstance(v, str):
        return v.strip()
    parts = []
    if isinstance(v, dict):
        parts.append(str(v.get("visual") or v.get("scene") or v.get("画面") or "").strip())
    elif isinstance(v, list):
        for e in v[:2]:
            if isinstance(e, str):
                parts.append(e.strip())
            elif isinstance(e, dict):
                parts.append(str(e.get("visual") or e.get("scene") or "").strip())
    return "；".join(p for p in parts if p)[:260]


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def file_md5(path):
    with open(path, "rb") as f:
        return md5_bytes(f.read())


def ledger_path():
    return os.path.join(REPO, "assets", "images", "USED.json")


def load_ledger():
    try:
        with open(ledger_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_ledger(led):
    with open(ledger_path(), "w", encoding="utf-8") as f:
        json.dump(led, f, ensure_ascii=False, indent=1, sort_keys=True)


def to_jpeg(src_png, dest):
    """PNG → 缩放 JPEG。优先 PIL，缺 PIL 时用 ffmpeg（cron 会话的 python3 不一定是同一个）。"""
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image is not None:
        im = Image.open(src_png).convert("RGB")
        if im.width > MAX_W:
            im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
        im.save(dest, "JPEG", quality=JPEG_Q, optimize=True)
        return im.size
    ffmpeg = next((p for p in (shutil.which("ffmpeg"), "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg")
                   if p and os.path.exists(p)), None)
    if not ffmpeg:
        raise RuntimeError("PIL 与 ffmpeg 都不可用，无法压缩入库")
    r = run([ffmpeg, "-y", "-loglevel", "error", "-i", src_png,
             "-vf", f"scale='min({MAX_W},iw)':-2", "-q:v", "4", dest], timeout=120)
    if r.returncode != 0 or not os.path.exists(dest) or os.path.getsize(dest) < 2000:
        raise RuntimeError("ffmpeg 压缩失败：" + clean(r.stdout + r.stderr)[-200:])
    probe = run([ffmpeg.replace("ffmpeg", "ffprobe"), "-v", "error",
                 "-select_streams", "v:0", "-show_entries", "stream=width,height",
                 "-of", "csv=p=0:s=x", dest], timeout=60)
    try:
        w, h = probe.stdout.strip().split("x")
        return int(w), int(h)
    except Exception:
        return MAX_W, 0


def gen_one(name, prompt, seed, tmpdir):
    """调 bl 出图 → 缩放入库。返回 (ok, info)。"""
    png = os.path.join(tmpdir, f"{name}.png")
    for attempt in (1, 2):
        r = run([BL, "image", "generate", "--model", IMAGE_MODEL, "--size", SIZE,
                 "--n", "1", "--watermark", "false", "--seed", str(seed + attempt - 1),
                 "--negative-prompt", NEG, "--prompt", prompt,
                 "--out-dir", tmpdir, "--out-prefix", name,
                 "--timeout", "120", "--quiet", "--biz-from", "whats-up"], timeout=200)
        if r.returncode == 0 and os.path.exists(png):
            return png, seed + attempt - 1, clean(r.stderr)[-120:]
        print(f"  [{name}] attempt {attempt} 失败 rc={r.returncode}: {clean(r.stdout + r.stderr)[-160:]}")
    return None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("week")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true", help="已存在的图也重画")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--dest", default="")
    ap.add_argument("--keep-tmp", action="store_true", help="保留中间 PNG 便于人工挑片")
    ap.add_argument("--no-scenes", action="store_true", help="跳过 LLM 画面简报，直接用版块母题")
    args = ap.parse_args()

    week = args.week
    dest_dir = args.dest or os.path.join(REPO, "assets", "images", week)
    os.makedirs(dest_dir, exist_ok=True)
    repo_env_key("ALIBABA_TOKEN_PLAN_API_KEY")

    only = set(x.strip() for x in args.only.split(",") if x.strip())
    items = read_section_items(week)
    scenes = ({} if args.no_scenes else gen_scenes(week, items)) or {}
    ledger = load_ledger()

    targets = [s for s in SECTIONS if not only or s[0] in only]
    todo, skipped = [], []
    for name, emo, cn, motif, must in targets:
        dest = os.path.join(dest_dir, f"{name}.jpg")
        if os.path.exists(dest) and not args.force:
            skipped.append(name)
            continue
        scene = (scenes.get(name) or "").strip().rstrip("。.;； ") or motif
        if len(scene) > 220:
            scene = scene[:220]
        prompt = f"{emo}「{cn}」版块配图，硬性要求：{must}。本期画面：{scene}。{STYLE}"
        # 本期画面被内容审核拦下时（新闻场景常见 DataInspectionFailed），退到版块母题再试一次
        safe = f"{emo}「{cn}」版块配图，硬性要求：{must}。{motif}。{STYLE}"
        seed = zlib.crc32(f"{week}:{name}:{scene}".encode()) % 2147483000
        todo.append((name, emo, cn, prompt, seed, safe))

    results, credits_lines = {}, []
    tmpdir = tempfile.mkdtemp(prefix=f"wup-{week}-", dir=os.environ.get("TMPDIR", "/opt/data/cache/scratch"))
    with ThreadPoolExecutor(max_workers=max(1, min(args.jobs, 4))) as ex:
        futs = {ex.submit(gen_one, n, p, s, tmpdir): n for n, _, _, p, s, _sf in todo}
        meta = {n: (e, c, p, s, sf) for n, e, c, p, s, sf in todo}
        for fut, name in futs.items():
            png, used_seed, note = fut.result()
            emo, cn, prompt, seed, safe = meta[name]
            if not png:
                print(f"  [{name}] 本期画面出图失败（多为内容审核拦截），退回版块母题重试")
                png, used_seed, note = gen_one(name, safe, seed + 991, tmpdir)
                if png:
                    prompt = safe
            if not png:
                print(f"  ✗ {name}: 生成失败（交 openverse 兜底）")
                continue
            dest = os.path.join(dest_dir, f"{name}.jpg")
            size = to_jpeg(png, dest)
            h = file_md5(dest)
            if h in ledger:
                print(f"  ⚠ {name}: md5 与往期重复（{ledger[h].get('week')}），重画一张")
                png2, s2, _ = gen_one(name, prompt + "。换一个完全不同的构图与视角", (used_seed or 0) + 7717, tmpdir)
                if png2:
                    to_jpeg(png2, dest)
                    h = file_md5(dest)
                    used_seed = s2
            ledger[h] = {"week": week, "file": name, "kind": "ai:" + IMAGE_MODEL,
                         "url": f"ai://{IMAGE_MODEL}/{week}/{name}"}
            credits_lines.append((name, f"- {name}.jpg: 「{cn}」版块 AI 生成配图（{IMAGE_MODEL}，seed={used_seed}，"
                                  f"{size[0]}×{size[1]}，无第三方版权素材）\n  prompt: {prompt}"))
            results[name] = os.path.getsize(dest)
            print(f"  ✓ {name}.jpg {size[0]}×{size[1]} {results[name]//1024}KB")

    if credits_lines:
        cpath = os.path.join(dest_dir, "CREDITS.md")
        old = []
        if os.path.exists(cpath):
            with open(cpath, encoding="utf-8") as f:
                old = [l for l in f.read().splitlines() if l.startswith("- ") and
                       not any(l.startswith(f"- {n}.jpg:") for n, _, _, _, _ in targets)]
        body = (f"# {week} 配图来源\n\n"
                f"本期配图由 AI 生成（阿里云百炼 {IMAGE_MODEL}，水印关闭），不含第三方版权图片。\n\n"
                + "\n".join(old + [c for _, c in sorted(credits_lines,
                                                        key=lambda x: [s[0] for s in SECTIONS].index(x[0]) if x[0] in [s[0] for s in SECTIONS] else 9)]))
        with open(cpath, "w", encoding="utf-8") as f:
            f.write(body + "\n")
    save_ledger(ledger)

    missing = [n for n, _, _, _, _ in targets if n not in results and n not in skipped]
    print(("MISSING: " + ", ".join(missing)) if missing else "ALL TARGETS OK")
    if skipped:
        print("SKIPPED(已存在，--force 可重画): " + ", ".join(skipped))
    if not results and missing:
        sys.exit(2)


if __name__ == "__main__":
    main()
