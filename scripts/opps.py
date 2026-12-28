#!/usr/bin/env python3
"""机会清单：有申请窗口的出国机会（签证、项目、奖学金），存在 data/opportunities.json，发刊时每天对一遍，免得错过。

用法：
  python3 scripts/opps.py --due 2026-12-29   # 这一期要提醒的机会，没有就输出「今天没有要提醒的机会」
  python3 scripts/opps.py                    # 列出全部（截止日已过的标「已过」）
  python3 scripts/opps.py --add path/to/opp.json   # 加一条，或用同名 slug 更新

提醒时间：开放当天、截止前 14 天、截止前 3 天，以及 check（日期还没公布时，到这天去官网查）。
按「上一期之后到这一期」计算，漏发过一期也会在下一期补上。

每条的字段：
  slug    小写字母、数字、连字符，例如 au-462-ballot-2027
  title   名称（30 字以内）
  who     谁能申请（60 字以内）
  step    第一步做什么（60 字以内）
  opens、closes、check   日期 YYYY-MM-DD，至少写一个；没公布的不猜，写 check
  sources 至少 1 个原文直链，官方页面优先 [{"name": "...", "url": "..."}]
这是公开仓库：只写机会本身，不写谁打算申请、为什么。
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import add_issue
from add_issue import DATE_RE, SLUG_RE, check_sources, fail

BEFORE_CLOSE = (14, 3)
LIMITS = {"title": 30, "who": 60, "step": 60}
DATES = ("opens", "closes", "check")


def store():
    return add_issue.ROOT / "data" / "opportunities.json"


def load():
    return json.loads(store().read_text(encoding="utf-8")) if store().exists() else []


def to_date(value, where):
    try:
        if not DATE_RE.match(str(value)):
            raise ValueError
        return date.fromisoformat(value)
    except ValueError:
        fail(f"{where} 要写成 YYYY-MM-DD")


def normalize(o):
    if not SLUG_RE.match(str(o.get("slug", ""))):
        fail("slug 只能用小写字母、数字和连字符，例如 au-462-ballot-2027")
    for f, limit in LIMITS.items():
        if not o.get(f) or len(o[f]) > limit:
            fail(f"需要 {f}，{limit} 字以内")
    days = {f: to_date(o[f], f) for f in DATES if o.get(f)}
    if not days:
        fail("opens、closes、check 至少写一个；日期没公布就写 check（哪天再去官网查）")
    if "opens" in days and "closes" in days and days["opens"] > days["closes"]:
        fail("opens 晚于 closes")
    if not o.get("sources"):
        fail("需要 sources：至少 1 个原文直链，官方页面优先")
    check_sources(o["sources"], "sources")
    return {k: o[k] for k in ("slug", *LIMITS, *DATES, "sources") if o.get(k)}


def milestones(o):
    out = []
    if o.get("opens"):
        out.append((date.fromisoformat(o["opens"]), "开放申请"))
    if o.get("closes"):
        end = date.fromisoformat(o["closes"])
        out += [(end - timedelta(days=n), "快截止") for n in BEFORE_CLOSE]
    if o.get("check"):
        out.append((date.fromisoformat(o["check"]), "去官网查开放日期"))
    return out


def due(opps, day, since):
    """since 之后到 day 为止到点的提醒，每个机会只留最近一个；已截止的不提醒。"""
    out = []
    for o in opps:
        if o.get("closes") and date.fromisoformat(o["closes"]) < day:
            continue
        hits = [m for m in milestones(o) if since < m[0] <= day]
        if hits:
            out.append((o, max(hits)[1]))
    return out


def show(o, note=""):
    span = " ".join("%s %s" % (n, o[f]) for f, n in (("opens", "开放"), ("closes", "截止"), ("check", "复查")) if o.get(f))
    links = " ".join(s["url"] for s in o["sources"])
    return f'{note}{o["title"]}（{o["slug"]}）｜{span}｜谁能申请：{o["who"]}｜第一步：{o["step"]}｜{links}'


def main(argv):
    opps = load()
    if not argv:
        today = add_issue.datetime.now(add_issue.JST).date().isoformat()
        for o in opps:
            print(show(o, "已过：" if o.get("closes", "9999") < today else ""))
        return
    if argv[0] == "--due" and len(argv) == 2:
        day = to_date(argv[1], "--due")
        past = [x["date"] for x in add_issue.load_all() if x["date"] < argv[1]]
        since = date.fromisoformat(max(past)) if past else day - timedelta(days=1)
        rows = due(opps, day, since)
        for o, why in rows:
            left = f'，还剩 {(date.fromisoformat(o["closes"]) - day).days} 天' if why == "快截止" else ""
            print(show(o, f"【{why}{left}】"))
        if not rows:
            print("今天没有要提醒的机会")
        return
    if argv[0] == "--add" and len(argv) == 2:
        o = normalize(json.loads(Path(argv[1]).read_text(encoding="utf-8")))
        opps = [x for x in opps if x["slug"] != o["slug"]] + [o]
        opps.sort(key=lambda x: min(x[f] for f in DATES if x.get(f)))
        store().write_text(json.dumps(opps, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("已写入：" + show(o))
        return
    fail(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
