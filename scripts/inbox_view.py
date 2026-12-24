#!/usr/bin/env python3
"""把收件箱里最近 30 小时的候选全部列出来，每条一行，由发刊的模型自己判断取舍和共识。

收件箱不进仓库：第一次运行时现抓一份放在 /tmp/signal-inbox（约 1 分钟），30 分钟内复用，--fresh 强制重抓。
程序只做三件事：去掉重复标题（合并时列出各家来源）、按关注清单分组、标明能不能当出处。不截断、不打分。
清单写进 /tmp/signal-inbox/list.txt，屏幕上只显示说明、⚠ 和各组条数。
每条前面有编号，`python3 scripts/read.py 编号 …` 直接读原文。
--checked 输出抓取成功的来源名称，供 scan.checked 使用。
"""
import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

UTC = timezone.utc
JST = timezone(timedelta(hours=9))
INBOX = Path("/tmp/signal-inbox")
LISTING = "listing.json"       # 编号 → 网址，给 read.py 用
LIST_FILE = "list.txt"         # 完整清单。太长，直接打印会被截断，所以写成文件
REUSE_MIN = 30

GROUPS = ["Anthropic/Claude", "OpenAI/ChatGPT", "Google/Gemini", "Meta/Muse", "英伟达", "苹果", "SpaceX",
          "AI与教育", "留学与签证政策", "英语教学与语言培训行业",
          "芯片", "人形机器人", "自动驾驶", "脑机接口", "AI全行业", "日程", "中国区", "清单外"]
FLAGS = {"rumor": "传闻类来源", "money_people": "融资/人事/股价", "domestic": "中国区"}


def pdt(value):
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def when(it):
    return pdt(it.get("publishedAt")) or pdt(it.get("firstSeen"))


def fmt_time(it):
    t = when(it)
    if not t:
        return "时间不明"
    if it.get("dateOnly"):
        return t.astimezone(UTC).strftime("%m-%d")      # 来源只给了日期，不显示时刻
    return ("" if pdt(it.get("publishedAt")) else "~") + t.astimezone(JST).strftime("%m-%d %H:%M")


def outlet(it):
    """这条是谁发的。聚合站的条目写原发布方。"""
    return re.sub(r"^https?://(?:www\.)?|/$", "", it.get("origin") or "") or it["sourceName"]


def group_of(it):
    """每条只进一组：先看重点对象，再看雷达领域。"""
    if it.get("eventAt"):
        return "日程"
    if "domestic" in it.get("flags", []) and it["layer"] != 1:
        return "中国区"
    tags = it.get("watch", []) + it.get("topics", [])
    return next((g for g in GROUPS if g in tags), "AI全行业" if it["layer"] == 2 else "清单外")


def title_key(title):
    """去掉末尾的「 - 媒体名」「 | 媒体名」和标点后比较。"""
    core = re.sub(r"\s+[|–—-]\s+[^|–—-]{2,30}$", "", title)
    return re.sub(r"[\W_]+", "", core.lower()) or title


def merge(items):
    """同一标题只列一行：优先留能当出处的那条，其他来源记在 also 里。"""
    rows = {}
    for it in items:
        rows.setdefault(title_key(it["title"]), []).append(it)
    out = []
    for same in rows.values():
        best = min(same, key=lambda i: (i.get("role") != "primary", i.get("tier", 9)))
        names = dict.fromkeys(outlet(i) for i in same)
        names.pop(outlet(best), None)
        out.append(dict(best, also=list(names), group=min((group_of(i) for i in same), key=GROUPS.index)))
    return out


def line(it, no):
    flags = [FLAGS[f] for f in it.get("flags", []) if f in FLAGS and not (f == "domestic" and it["group"] == "中国区")]
    ev = pdt(it.get("eventAt"))
    return "%d %s%s · %s%s · %s%s%s" % (
        no, "✓" if it.get("role") == "primary" else "", fmt_time(it), outlet(it),
        "、" + "、".join(it["also"]) if it["also"] else "",
        "【%s】" % "、".join(flags) if flags else "", it["title"],
        "（事件时间 %s）" % ev.astimezone(JST).strftime("%m-%d %H:%M") if ev else
        "（HN %s 分）" % it["meta"]["points"] if it.get("meta", {}).get("points") else "")


def ensure_inbox(d, force):
    """收件箱不存在、超过 30 分钟或要求重抓时现抓一份。失败时返回错误说明，不抛异常。"""
    items = d / "items.json"
    if not force and items.exists() and time.time() - items.stat().st_mtime < REUSE_MIN * 60:
        return None
    try:
        r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "fetch_inbox.py"), "--out", str(d)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            return ((r.stderr or r.stdout).strip().splitlines() or ["退出码 %d" % r.returncode])[-1][:160]
    except Exception as e:      # 现抓失败不能挡住任务
        return str(e)[:160]
    return None


def in_window(it, now, hours):
    lo, ev = now - timedelta(hours=hours), pdt(it.get("eventAt"))
    if ev:
        return lo <= ev <= now + timedelta(days=7)
    t = when(it)
    return bool(t and t >= lo)


def problem(s):
    """这个源这次的问题；没问题返回 None。抓到 0 条、读不出日期也算，否则会悄悄漏掉新闻。"""
    return s.get("warn") if s["ok"] else s.get("error") or "未知"


def print_warnings(sources):
    bad = [s for s in sources if problem(s)]
    gn_bad = [s for s in bad if s["id"].startswith("gn-")]
    if gn_bad:
        print("⚠ 谷歌新闻 %d 组里有 %d 组这次没抓到（%s）：%s。这些对象的媒体报道会明显变少，要用搜索逐个补查。" % (
            sum(s["id"].startswith("gn-") for s in sources), len(gn_bad), problem(gn_bad[0]),
            "；".join(re.sub(r"^Google 新闻：?", "", s["name"]) for s in gn_bad)))
    rest = [s for s in bad if s not in gn_bad]
    if rest:
        print("⚠ 这次没抓到的源（需要时用搜索补查）：" + "；".join("%s（%s）" % (s["name"], problem(s)) for s in rest))


def main():
    ap = argparse.ArgumentParser(description="列出收件箱候选")
    ap.add_argument("--hours", type=float, default=30)
    ap.add_argument("--checked", action="store_true", help="只输出抓取成功的来源名")
    ap.add_argument("--dir", help="直接读这个目录里的收件箱，不现抓（测试用）")
    ap.add_argument("--fresh", action="store_true", help="不复用 30 分钟内的结果，强制重抓")
    args = ap.parse_args()
    d = Path(args.dir) if args.dir else INBOX
    err = None if args.dir else ensure_inbox(d, args.fresh)
    try:
        doc = json.loads((d / "items.json").read_text(encoding="utf-8"))
        sources = json.loads((d / "source-status.json").read_text(encoding="utf-8")).get("sources", [])
    except (OSError, json.JSONDecodeError) as e:
        print("⚠ 收件箱现抓失败（%s）。请按信源规则用搜索补全，并在最终回复里说明收件箱不可用。" % (err or e))
        return 1
    if args.checked:
        ok = [s for s in sources if not problem(s)]
        names = [s["name"] for s in ok if not s["id"].startswith("gn-")]
        gn = len(ok) - len(names)
        print(json.dumps(names + (["Google 新闻关键词搜索（%d 组）" % gn] if gn else []), ensure_ascii=False))
        return 0

    now = datetime.now(UTC)
    items = [it for it in doc.get("items", []) if in_window(it, now, args.hours)]
    items.sort(key=lambda i: when(i) or now, reverse=True)
    logs = [dict(i, also=[], group="") for i in items if i.get("kind") == "changelog"]
    news = merge([i for i in items if i.get("kind") != "changelog"])
    gen = pdt(doc.get("generatedAt"))
    stamp = gen.astimezone(JST).strftime("%m-%d %H:%M") if gen else "?"

    print("# 收件箱（东京时间 %s 生成，最近 %g 小时，共 %d 条候选）" % (stamp, args.hours, len(news) + len(logs)))
    print("格式：编号、时间、来源、标题。✓ 可以当出处；没有 ✓ 的只是线索，要回到原文。同一标题的多家来源合并在一行；"
          "同一件事常有不同标题、分在不同组，判断几家在报时请跨组合并。读原文：python3 scripts/read.py 编号 …")
    if err:
        print("⚠ 这次现抓失败（%s），下面是 %s 的旧结果。" % (err, stamp))
    print_warnings(sources)

    urls, lines, counts = {}, [], []

    def show(name, rows):
        counts.append("%s %d" % (name, len(rows)))
        lines.append("\n## %s（%d）" % (name, len(rows)))
        for it in rows:
            urls[len(urls) + 1] = dict(url=it["url"], title=it["title"], primary=it.get("role") == "primary")
            lines.append(line(it, len(urls)))
            if it.get("kind") == "changelog" and it.get("snippet"):
                lines.append("    " + it["snippet"])

    show("功能更新候选", logs)
    for g in GROUPS:
        rows = [i for i in news if i["group"] == g]
        if rows:
            show(g, rows)
    try:
        (d / LISTING).write_text(json.dumps(urls, ensure_ascii=False), encoding="utf-8")
        (d / LIST_FILE).write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
        print("各组条数：" + "、".join(counts))
        print("完整清单 %d 行：%s，从头读到尾再选" % (sum(x.count("\n") + 1 for x in lines), d / LIST_FILE))
    except OSError as e:
        print("⚠ 清单存不成文件（%s），直接打印；read.py 只能用网址" % e)
        print("\n".join(lines))
    print("scan.candidates 从 %d 起算，再加上搜索额外看过的条数。" % len(urls))
    return 0


if __name__ == "__main__":
    sys.exit(main())
