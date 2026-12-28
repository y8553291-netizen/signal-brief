#!/usr/bin/env python3
"""生成网页搜索用的数据：data/search/YYYY-MM.json，每月一个文件，每天只改当月那个。

平时由 add_issue.py 重建索引时一起生成，不用单独跑。
单独生成：python3 scripts/search_index.py [输出目录]   # 默认 data/search

每条的字段（字段名取短，减小下载量）：
  d 日期  k 类型（item 新闻 / up 功能更新 / special 专题 / model 模型卡）  c 分类  t 标题  b 正文
  可选：i 影响解读  u 怎么用  p 产品名（功能更新）  g slug（专题、模型卡）  s 来源 [[名称, 网址], …]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _sources(x):
    return [[s.get("name") or "来源", s["url"]] for s in x.get("sources", []) if s.get("url")]


def day_entries(day):
    """一天的页面数据（data/days/ 里的格式）拆成一条条可搜索的内容，顺序同网页：模型卡、专题、新闻、功能更新。"""
    d, out = day["date"], []
    for m in day.get("models", []):
        use = "、".join(f'{u["where"]} {u["value"]}' for u in m.get("use", []))
        out.append({"d": d, "k": "model", "c": "model", "t": m["name"], "g": m["slug"], "s": _sources(m),
                    "b": f'{m["org"]} 新模型，Arena 文本榜{m["rankText"]}。{use}可用。'})
    for sp in day.get("specials", []):
        parts = [sp["summary"]] + [f'{h["title"]}：{h["body"]}' for h in sp["highlights"]]
        parts += sp.get("forYou", []) + sp.get("availability", [])
        out.append({"d": d, "k": "special", "c": sp["cat"], "t": sp["title"], "g": sp["slug"],
                    "s": _sources(sp), "b": "\n".join(parts)})
    for x in day.get("issues", []):
        for it in x.get("items", []):
            e = {"d": d, "k": "item", "c": it["cat"], "t": it["title"], "b": it["body"], "s": _sources(it)}
            if it.get("impact"):
                e["i"] = it["impact"]
            if it.get("use"):
                e["u"] = it["use"]
            out.append(e)
        for u in x.get("updates", []):
            out.append({"d": d, "k": "up", "c": "up", "p": u.get("product", ""), "t": u["text"], "b": "", "s": _sources(u)})
    return out


def build(days, out_dir):
    """days：每天的页面数据。写出每月一个文件，返回写了哪些月份。"""
    months = {}
    for day in sorted(days, key=lambda x: x["date"], reverse=True):
        months.setdefault(day["date"][:7], []).extend(day_entries(day))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for month, entries in months.items():
        # 每条占一行：每天的 git 差异只有新增的那几行
        body = ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in entries)
        (out_dir / f"{month}.json").write_text(f"[\n{body}\n]\n", encoding="utf-8")
    return sorted(months)


if __name__ == "__main__":
    days = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "data" / "days").glob("*.json")]
    out = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "search"
    print("已生成搜索数据：" + "、".join(build(days, out)))
