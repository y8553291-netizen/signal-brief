#!/usr/bin/env python3
"""Signal 数据脚本。

用法：
  python3 scripts/add_issue.py path/to/issue.json          # 校验并写入一期，然后重建索引
  python3 scripts/add_issue.py path/to/issue.json --force  # 覆盖同名一期
  python3 scripts/add_issue.py --exists 2026-09-30-1morning  # 已存在则退出码 0，否则 1
  python3 scripts/add_issue.py --recent 3                  # 列出最近 N 期写过的内容（去重和跟进用，不含链接）
  python3 scripts/add_issue.py --art                       # 列出全部封面造型、含义和最近哪天用过
  python3 scripts/add_issue.py --rebuild                   # 只重建 data/index.json、data/days/、data/search/ 和 data/latest.json
  python3 scripts/add_issue.py --special path/to/special.json [--force]  # 写入一份发布会专题（格式见 specials.md）
  python3 scripts/add_issue.py --special-exists devday-2026  # 该专题已存在则退出码 0，否则 1
  python3 scripts/add_issue.py --specials                  # 列出已有专题（slug、日期、标题）
  python3 scripts/add_issue.py --model path/to/model.json [--force]  # 写入一张新模型卡（格式见 models.md；--force 覆盖同名卡）
  python3 scripts/add_issue.py --model-exists gemini-4-argon  # 该卡已存在则退出码 0，否则 1
  python3 scripts/add_issue.py --models                    # 列出已有新模型卡（slug、日期、模型名）

每条新闻必须有：
  cat    model | policy | product | biz | china | research
  title  标题（30 字以内）
  body   正文，头条和必看通常 100–140 字，更多动态 80–120 字，最多 150 字（怎么写见 README「写法」）
  score  重要度 1–10（打分标准见 README）
  tier   lead（头条，恰好 1 条）| must（必看，0–3 条）| brief（其余）
  summary 仅头条需要：一句话摘要（40 字以内），小组件大号显示
  sources 至少 1 个原文直链 [{"name": "...", "url": "..."}]
  impact  可选，「影响」解读（80 字以内）：只给头条和必看，每期最多 2 条；何时写、写什么见 README「影响解读」
  use     可选，「怎么用」（80 字以内）：读者能照着做的事，只给头条和必看；和 impact 二选一，见 README「怎么用」
  before  可选，前情（60 字以内）：不知道之前的事就读不懂的新闻才写，不带「前情」二字，正文不再重复；见 README「前情」
  level   每条必填，消息可靠程度：official 官方公布 | many 多家证实 | single 仅一家报道 | none 不标（个人或匿名者自行发布的）；
          看消息最初从哪来，见 README「可靠程度」
  note    一句补充（40 字以内），显示在来源旁边：single 和 none 必填，写清消息出自谁、有没有得到证实；其余需要时写
  chart   可选，数据图，只给头条和必看，每期最多 1 张：{"title": "比什么（24 字以内）", "rows": [["名称", "显示的数字", 数值], …]}
          2–4 行，这条新闻说的那个放最后一行（页面用当天的颜色标出）；见 README「数据图」
  art     头条和必看各写一个：封面造型的名字，用 --art 看有哪些、最近用过哪些，怎么挑见 README「造型」。漏写或写错不会报错，自动用中性的 bowl
每期通常 5–8 条。少于 5 条时必须写 short：一句话说明为什么不够（60 字以内，不在网页显示）；够 5 条时 short 会被丢弃。
每期可以有 watch（「接下来」，可省略）：日期已定、读者会想提前知道的事，字符串数组，每条一件事、60 字以内，见 README「接下来」。
每期可以有 pending（可省略）：还没有结果、下一期要继续查的事，字符串数组。网页不显示，--recent 会列出来。
字数按中文算，英文字母、数字和半角符号算半个字。
每期可以有 updates（「功能更新」板块，可省略）：关注产品中可直接感知的能力变化，不放后端和工程细节。
  [{"product": "Claude Code", "text": "一句话说明可感知的变化（80 字以内）", "date": "2026-10-16", "sources": [{"name": "...", "url": "..."}]}]
  product 是产品名（14 字以内，例如 ChatGPT、Codex、Claude Code、Claude、Gemini）；date 是官方发布日期（可省略）；sources 至少 1 个官方来源；最多 8 条，不打分、不分档。
  text 里写清适用范围（订阅、地区、平台有限制时）；和最近 14 天写过的几乎一样会报错。
每期还要有 scan：{"checked": [实际检查过的来源名称], "candidates": 看过的候选条数}，见 sources.md
写入时按 头条 → 必看 → 其余、同档内按 score 从高到低 自动排序。

写入的文件：
  data/issues/<key>.json   单期原始数据
  data/index.json          网页读取的日期目录：每天有哪几期、当天标题（很小）
  data/days/<date>.json    网页按需加载的某一天全部内容（期刊、专题、新模型卡）
  data/search/<YYYY-MM>.json 网页搜索用，每月一个（由 search_index.py 生成）
  data/specials/<slug>.json 发布会专题，挂在所属日期的页面最上方
  data/models/<slug>.json   新模型卡（排第几、怎么用上），挂在模型发布那天的页面最上方
  data/latest.json         小组件读取：最新一期的摘要（当天新出了模型卡或专题时，头条换成它）
"""
import json, math, re, sys
from difflib import SequenceMatcher
from urllib.parse import urlsplit
from datetime import datetime, timedelta, timezone
from pathlib import Path

import search_index

JST = timezone(timedelta(hours=9))

ROOT = Path(__file__).resolve().parent.parent
ISSUES = ROOT / "data" / "issues"
SPECIALS = ROOT / "data" / "specials"
MODELS = ROOT / "data" / "models"
# 新模型卡：只有在 Arena 文本榜上排进前几名（按模型算，并列同名次）才出卡
CARD_TOP = 5
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# 分类颜色的唯一来源：[浅色文字, 深色文字, 分类名, 封面底色]。写进 index.json 和 latest.json，网页和两端小组件读取后覆盖内置默认值。
# 封面底色就是 art/ 里那一类图的墙色（白字对比度都在 4.5 以上），要改颜色得先用 art/make.py 重出全部图，见 README「设计规则」。
CAT_STYLE = {
    "model":    ["#1546e0", "#8fb0ff", "模型", "#1c45e4"],
    "policy":   ["#6a35d8", "#c3a8ff", "政策", "#6a36dc"],
    "product":  ["#00784a", "#74d6a0", "产品", "#107e49"],
    "biz":      ["#c93600", "#ff9a6e", "商业", "#d5370e"],
    "china":    ["#c9183f", "#ff9aa6", "中国", "#d51e3e"],
    "research": ["#007392", "#74cfe4", "研究", "#107695"],
}
# 没更新过的旧版 Mac 小组件读第 4 到 6 个值画渐变、要有 9 个值才认，后面补上同一个颜色
CATS_OUT = {k: v + [v[3], v[3], "#ffffff", v[3], "#ffffff"] for k, v in CAT_STYLE.items()}
# 封面造型：头条和必看各配一个（字段 art），按「发生了什么」挑，不按公司或产品挑。图在 art/<名字>-<分类>.webp，每个造型六种颜色都有。
# 只从这里选，不现画。怎么挑见 README「造型」；真要加新的，先用 art/make.py 出图再登记。
ART = {
    # 出了什么事
    "missing":  "十二格缺一格：被偷、泄露、丢失",
    "copy":     "圆盘和它压出的坑：照着学、抄袭、仿冒、拿别人的数据训练",
    "louvre":   "百叶拨开一道缝：偷看、监视、收集隐私",
    "pierce":   "杆子穿透板子：攻破、漏洞、入侵",
    "drift":    "一颗球离了队：失控、跑偏、擅自行动、意外",
    "imprint":  "少了几颗球：删除、撤下、停用、裁员",
    "fall":     "一排板子倒下：下滑、落空、暴跌、连锁反应",
    "split":    "圆裂成两半：起诉、对立、决裂、分歧",
    # 规则和决定
    "gate":     "敞开的拱门：放行、批准、开放使用、开源、开始申请",
    "shut":     "拱门被封死：禁止、叫停、拒绝、制裁",
    "narrow":   "框一层层收紧：限制、收紧、配额、降额",
    "balance":  "天平：审理、裁定、监管、权衡利弊",
    "check":    "对勾：通过、签署、证实、达标",
    "inspect":  "放大镜：检查、评估、审计、调查",
    "clock":    "缺一角的钟面：截止日期、推迟、等待期、倒计时",
    "together": "八个圆盘：几家联手、共同承诺、联盟",
    "curtain":  "幕布拉开：发布会、首次亮相",
    "theater":  "半圆看台围着舞台：发布会、大会、公开活动",
    "shelf":    "格架上摆着好几样：发布会、一次公布多项产品",
    "reveal":   "揭起一角：公布内情、曝光、披露文件、财报",
    # 产品和技术
    "layers":   "一层层叠高：新模型、大版本升级",
    "dawn":     "太阳升起：新模型、全新系列登场",
    "grow":     "一颗比一颗大：新模型、同系列又进一代",
    "hatch":    "壳打开露出新的球：新模型、首个同类产品问世",
    "rise":     "台阶往上：增长、提速、登顶、价格上涨",
    "swap":     "方块换成球：更换、替代、迁移、旧的下线",
    "voice":    "声波：语音、音频、音乐、听写",
    "talk":     "两个对话框：聊天、口语、对话、表态、谈判",
    "cursor":   "鼠标箭头：智能体代操作电脑、桌面软件、浏览器",
    "device":   "手机：手机和随身设备、手机系统",
    "lens":     "镜头：拍照、看图、生图、视频、智能眼镜",
    "lock":     "锁眼：加密、密码、账号安全",
    "build":    "搭起来的积木：做东西、教具、编程、开发工具",
    "book":     "摊开的书：学习方法、课堂、教育政策",
    "chip":     "芯片：芯片、半导体出口",
    "rack":     "机柜：数据中心、算力、云服务、耗电",
    # 公司和科学
    "coins":    "三摞硬币：融资、营收、定价、罚款、大额采购",
    "link":     "两个环扣住：合作、收购、合并、接入",
    "globe":    "地球：跨国、留学、签证、国际关系",
    "orbit":    "球沿着轨道走：航天、卫星、天文",
    "solids":   "方、圆、三角：数学、物理、生命科学等基础研究",
    # 中性，只有光和影子
    "bowl":     "一个浅坑：哪个都不贴切时用",
    "column":   "一根柱子：人物、任命、个人动向，也可作中性用",
    "horizon":  "一道横线：伤亡、灾难、战争、去世，一律用这个",
}
ART_DEFAULT, ART_REPEAT_DAYS = "bowl", 5   # 头条的造型几天内尽量不重复
# 新模型和发布会的封面轮着用，写卡、写专题时不填 art 就自动挑最久没用的（rotate_art）
MODEL_ART = ("layers", "dawn", "grow", "hatch")
SPECIAL_ART = ("curtain", "theater", "shelf")
SPECIAL_TOP = 3   # 发布会页最上面几项配画面，其余只有文字
CATS = set(CAT_STYLE)
TIERS = {"lead": 0, "must": 1, "brief": 2}
HEADLINE_MAX, TITLE_MAX, BODY_MAX = 20, 30, 150   # 字数上限：简报要短，写长了直接报错让任务改短
IMPACT_MAX, IMPACT_PER_ISSUE = 80, 2   # 影响解读：只给头条和必看里经过别的环节才起作用的新闻（见 README）
LEVELS = {"official", "many", "single", "none"}   # 消息可靠程度，按消息最初从哪来判断（见 README）
BEFORE_MAX, NOTE_MAX = 60, 40
CHART_PER_ISSUE, CHART_TITLE_MAX, CHART_LABEL_MAX = 1, 24, 10
WATCH_MAX = 60   # 「接下来」每条只写一件事，写长了多半是几件事并在一起
MIN_ITEMS, SHORT_MAX = 5, 60   # 条数下限：少于 5 条必须在 short 里写明原因（见 README）
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# 跳转地址过一阵就失效，不能当出处
REDIRECT_HOSTS = {"news.google.com", "vertexaisearch.cloud.google.com", "t.co"}
UPDATE_REPEAT_DAYS = 14   # 功能更新和最近几天里写过的不能重复


def fail(msg):
    print(f"错误：{msg}", file=sys.stderr)
    sys.exit(2)


def size(text):
    """字数：英文字母、数字和半角符号算半个字，否则名字里有英文的句子会被迫压缩。"""
    return math.ceil(sum(0.5 if ch.isascii() else 1 for ch in str(text)))


def check_sources(sources, where):
    """出处必须是原文直链。"""
    for s in sources:
        url = str(s.get("url", ""))
        if not url.startswith(("http://", "https://")):
            fail(f"{where} 有无效来源链接")
        if urlsplit(url).hostname in REDIRECT_HOSTS:
            fail(f"{where} 的来源是跳转地址（{urlsplit(url).hostname}），换成原文直链")


def check_repeated_updates(d):
    """功能更新不重复：和最近 14 天里的某条几乎一样就报错。有新进展（扩大范围、正式上线）时把新进展写出来即可通过。"""
    day = datetime.fromisoformat(d["date"])
    for old in load_all():
        gap = (day - datetime.fromisoformat(old["date"])).days
        if not 0 < gap <= UPDATE_REPEAT_DAYS:
            continue
        for u in d.get("updates") or []:
            for o in old.get("updates") or []:
                if SequenceMatcher(None, u["text"], o["text"]).ratio() >= 0.8:
                    fail(f"功能更新「{u['text']}」在 {old['date']} 已经写过，删掉这条；有新进展就只写新进展")


def brief_text(d):
    """一期的纯文字：条目、功能更新和「接下来」。来源链接和检查过的信源名单对去重没用，不列。"""
    rows = ["# %s %s" % (d["date"], d["headline"])]
    rows += ["[%s·%s] %s｜%s" % (i["tier"], i["cat"], i["title"], i["body"]) for i in d["items"]]
    rows += ["[功能更新] %s %s：%s" % (u.get("date", ""), u["product"], u["text"]) for u in d.get("updates") or []]
    rows += ["[接下来] %s" % w for w in d.get("watch") or []]
    rows += ["[待跟进] %s" % w for w in d.get("pending") or []]
    return "\n".join(rows)


def check_level(it, where):
    """消息可靠程度：每条都要标，标了就要有对得上的来源。"""
    if it.get("level") not in LEVELS:
        fail(f"{where} 需要 level：official 官方公布、many 多家证实、single 仅一家报道、none 不标。看消息最初从哪来，见 README「可靠程度」")
    # 转载算原来那一家：「Reuters（MSN 转载）」和「Reuters」是同一家
    names = {re.sub(r"[（(].*", "", str(s.get("name") or "")).strip().lower() for s in it["sources"]} - {""}
    if it["level"] == "many" and len(names) < 2:
        fail(f"{where} 标了 many，但来源只有一家（转载算原来那家）：补上另一家自己采访核实的报道，找不到就标 single")
    note = str(it.pop("note", "") or "").strip()
    if it["level"] in ("single", "none") and not note:
        fail(f"{where} 标了 {it['level']}，要写 note：消息出自谁、有没有得到证实")
    if size(note) > NOTE_MAX:
        fail(f"{where}.note 有 {size(note)} 字，上限 {NOTE_MAX} 字")
    if note:
        it["note"] = note
    if it["level"] == "none":           # 网页只认前三种，不标的不写进数据
        del it["level"]


def check_chart(c, where):
    """数据图：条长按第三个值画，要和写出来的数字对得上。"""
    if not isinstance(c, dict) or not c.get("title") or size(c["title"]) > CHART_TITLE_MAX:
        fail(f"{where}.chart 需要 title（写清比的是什么，{CHART_TITLE_MAX} 字以内）")
    rows = c.get("rows")
    if not isinstance(rows, list) or not 2 <= len(rows) <= 4:
        fail(f"{where}.chart.rows 要 2–4 行")
    seen = []
    for r in rows:
        if not (isinstance(r, list) and len(r) == 3 and r[0] and isinstance(r[1], str) and num(r[2]) and r[2] >= 0):
            fail(f'{where}.chart.rows 每行是 ["名称", "显示的数字", 数值]，数值不能是文字或负数')
        if size(r[0]) > CHART_LABEL_MAX or size(r[1]) > CHART_LABEL_MAX:
            fail(f"{where}.chart 的名称和显示的数字各 {CHART_LABEL_MAX} 字以内：{r[0]} {r[1]}")
        m = re.search(r"\d[\d,]*(?:\.\d+)?", r[1])
        if not m:
            fail(f"{where}.chart 的「{r[1]}」里没有数字")
        seen.append((float(m.group().replace(",", "")), re.sub(r"[约近超逾多余\s]", "", r[1].replace(m.group(), "")), r[2]))
    top = max(seen, key=lambda x: x[2])
    if not top[2]:
        fail(f"{where}.chart 至少要有一个大于 0 的数值")
    # 单位相同时，条长的比例必须和数字的比例一致
    if len({u for _, u, _ in seen}) == 1 and any(abs(n / (top[0] or 1) - v / top[2]) > 0.01 for n, _, v in seen):
        fail(f"{where}.chart 的数值和显示的数字对不上，条长会画错")
    return {"title": c["title"], "rows": rows}


def pick_art(it, where):
    """封面造型：漏写、写错都不挡发刊，换成中性的，只提醒一句。"""
    name = str(it.get("art") or "").strip()
    if name not in ART:
        print(f"提醒：{where} 的 art「{name}」不在造型库里，先用中性的 {ART_DEFAULT}。想换就从 --art 里挑一个，改好后加 --force 重新写入")
        name = ART_DEFAULT
    it["art"] = name


def recent_art(before=None):
    """最近各造型的使用情况：{名字: (最近日期, 是不是头条)}，新的在前。"""
    seen = {}
    for d in load_all():
        if before and d["date"] >= before:
            continue
        for it in d["items"]:
            if it.get("art") and it["art"] not in seen:
                seen[it["art"]] = (d["date"], it["tier"] == "lead")
    return seen


def rotate_art(d, pool, today=()):
    """新模型和发布会各有几个造型轮着用。写了 art 就照写的；没写就先和当天那条新闻一致，否则挑最久没用的。"""
    if d.get("art") in ART:
        return
    last = {}
    for x in load_all():
        for it in x["items"]:
            if it.get("art"):
                last[it["art"]] = max(last.get(it["art"], ""), x["date"])
    for x in load_specials() + load_models():
        if x["slug"] != d["slug"] and x.get("art"):
            last[x["art"]] = max(last.get(x["art"], ""), x["date"])
    d["art"] = next((a for a in today if a in pool), None) or min(pool, key=lambda a: last.get(a, ""))
    print(f"封面造型：{d['art']}（{ART[d['art']]}）")


def check_art_repeats(d):
    """同一期里撞了，或头条和最近几天的头条撞了，提醒一句，不挡发刊。"""
    used = [it["art"] for it in d["items"] if it.get("art")]
    for name in sorted({n for n in used if used.count(n) > 1}):
        print(f"提醒：这一期有 {used.count(name)} 条都用了造型 {name}，能换就换一个")
    lead, day = next(it for it in d["items"] if it["tier"] == "lead"), datetime.fromisoformat(d["date"])
    for old in load_all():
        gap = (day - datetime.fromisoformat(old["date"])).days
        if 0 < gap <= ART_REPEAT_DAYS and lead["art"] != "horizon" and any(it["tier"] == "lead" and it.get("art") == lead["art"] for it in old["items"]):
            print(f"提醒：头条的造型 {lead['art']} 在 {old['date']} 的头条刚用过，有别的贴切的就换一个")


def normalize_created_at(value):
    try:
        stamp = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        fail("createdAt 不是 ISO 8601 时间")
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=JST)
    now = datetime.now(JST).replace(microsecond=0)
    if stamp > now:                 # 不能写未来时间：任务有时会把发刊时间估成整点或往后取整，按实际写入时间算
        stamp = now
    return stamp.astimezone(JST).isoformat()


def normalize(d):
    """校验一期数据并按档位、分数排序。出错直接退出。"""
    d.pop("skipped", None)          # 旧版提示词的字段，已不再使用，直接丢弃
    for f in ("key", "date", "edition", "createdAt", "headline", "items"):
        if f not in d:
            fail(f"缺少字段 {f}")
    if not DATE_RE.match(str(d["date"])):
        fail("date 格式应为 YYYY-MM-DD（东京时间（JST））")
    if d["edition"] != "morning":
        fail("edition 只能是 morning（每天只出早间一期）")
    expect = f'{d["date"]}-1morning'
    if d["key"] != expect:
        fail(f'key 应为 {expect}，实际是 {d["key"]}')
    d["createdAt"] = normalize_created_at(d["createdAt"])
    if not d["headline"] or size(d["headline"]) > HEADLINE_MAX:
        fail(f"headline 要在 {HEADLINE_MAX} 字以内，现在是 {size(d['headline'])} 字")
    items = d["items"]
    if not isinstance(items, list) or not items:
        fail("items 必须是非空数组")
    for i, it in enumerate(items):
        for f in ("cat", "title", "body", "score", "tier"):
            if it.get(f) in (None, ""):
                fail(f"items[{i}] 缺少 {f}")
        if size(it["title"]) > TITLE_MAX:
            fail(f"items[{i}].title 有 {size(it['title'])} 字，上限 {TITLE_MAX} 字：换个更简单的说法，仍要是一句完整的话")
        if size(it["body"]) > BODY_MAX:
            fail(f"items[{i}].body 有 {size(it['body'])} 字，上限 {BODY_MAX} 字：删掉一两个次要的事实，不要把句子压短")
        if it["cat"] not in CATS:
            fail(f'items[{i}].cat 只能是 {sorted(CATS)}，实际是 {it["cat"]}')
        if it["tier"] not in TIERS:
            fail(f'items[{i}].tier 只能是 lead / must / brief，实际是 {it["tier"]}')
        if not isinstance(it["score"], int) or not 1 <= it["score"] <= 10:
            fail(f"items[{i}].score 必须是 1–10 的整数")
        if not it.get("sources"):
            fail(f"items[{i}] 没有来源（sources）：每条至少要有 1 个能打开的原文链接，找不到就换一条")
        check_sources(it["sources"], f"items[{i}]")
        it.pop("must", None)
        check_level(it, f"items[{i}]")
        if it["tier"] == "brief":
            it.pop("art", None)
        else:
            pick_art(it, f"items[{i}]")
        before = str(it.pop("before", "") or "").strip()
        if size(before) > BEFORE_MAX:
            fail(f"items[{i}].before 有 {size(before)} 字，上限 {BEFORE_MAX} 字：只留看懂这条必需的那一件事")
        if before.startswith("前情"):
            fail(f"items[{i}].before 不用写「前情」二字，网页会自动加")
        if before:
            it["before"] = before
        if not it.get("chart"):
            it.pop("chart", None)
        elif it["tier"] == "brief":
            fail(f"items[{i}] 是 brief，不放 chart：数据图只给头条和必看")
        else:
            it["chart"] = check_chart(it["chart"], f"items[{i}]")
        if "impact" in it:
            imp = str(it["impact"] or "").strip()
            if not imp:
                it.pop("impact")
            elif it["tier"] == "brief":
                fail(f"items[{i}] 是 brief，不写 impact：影响解读只给头条和必看")
            elif size(imp) > IMPACT_MAX:
                fail(f"items[{i}].impact 有 {size(imp)} 字，上限 {IMPACT_MAX} 字：只写落到谁身上、变什么，以及在什么条件下")
            else:
                it["impact"] = imp
        if "use" in it:
            use = str(it["use"] or "").strip()
            if not use:
                it.pop("use")
            elif it["tier"] == "brief":
                fail(f"items[{i}] 是 brief，不写 use：真能用上的条目应放进必看")
            elif it.get("impact"):
                fail(f"items[{i}] 同时写了 use 和 impact，只留一个：能照着做的写 use")
            elif size(use) > IMPACT_MAX:
                fail(f"items[{i}].use 有 {size(use)} 字，上限 {IMPACT_MAX} 字：步骤多就只写第一步")
            else:
                it["use"] = use
    leads = [it for it in items if it["tier"] == "lead"]
    musts = [it for it in items if it["tier"] == "must"]
    for it in leads:
        if not it.get("summary") or size(it["summary"]) > 45:
            fail("头条需要 summary（一句话摘要，40 字以内）")
    if len(leads) != 1:
        fail(f"头条（lead）必须恰好 1 条，现在是 {len(leads)} 条")
    if len(musts) > 3:
        fail(f"必看（must）最多 3 条，现在是 {len(musts)} 条")
    n_imp = sum(1 for it in items if it.get("impact"))
    if n_imp > IMPACT_PER_ISSUE:
        fail(f"impact 每期最多 {IMPACT_PER_ISSUE} 条，现在是 {n_imp} 条：只留最需要讲清后续影响的")
    if sum(1 for it in items if it.get("chart")) > CHART_PER_ISSUE:
        fail(f"chart 每期最多 {CHART_PER_ISSUE} 张：只留画出来最省事的那条")
    short = str(d.pop("short", "") or "").strip()
    if len(items) < MIN_ITEMS:
        if not short:
            fail(f"本期只有 {len(items)} 条，少于 {MIN_ITEMS} 条。先看有没有漏掉能用上的和真正的大事；"
                 f"候选确实不够时，在 short 字段写明原因（{SHORT_MAX} 字以内），例如「周末，够格的候选只有 4 条」")
        if len(short) > SHORT_MAX:
            fail(f"short 要在 {SHORT_MAX} 字以内")
        d["short"] = short
    items.sort(key=lambda it: (TIERS[it["tier"]], -it["score"]))
    for f in ("watch", "pending"):
        if f in d and not (isinstance(d[f], list) and all(isinstance(x, str) for x in d[f])):
            fail(f"{f} 必须是字符串数组")
    for i, w in enumerate(d.get("watch") or []):
        if size(w) > WATCH_MAX:
            fail(f"watch[{i}] 有 {size(w)} 字，上限 {WATCH_MAX} 字：一条只写一件事；还没有结果、只是要继续查的放进 pending")
    ups = d.get("updates")
    if ups is not None:
        if not isinstance(ups, list) or len(ups) > 8:
            fail("updates 必须是数组，最多 8 条")
        for i, u in enumerate(ups):
            if not u.get("product") or len(u["product"]) > 14:
                fail(f"updates[{i}] 需要 product（产品名，14 字以内，例如 ChatGPT、Claude Code）")
            if not u.get("text") or size(u["text"]) > 80:
                fail(f"updates[{i}] 需要 text（一句话，80 字以内）")
            if u.get("date") and not DATE_RE.match(str(u["date"])):
                fail(f"updates[{i}].date 格式应为 YYYY-MM-DD")
            srcs = u.get("sources")
            if not isinstance(srcs, list) or not srcs:
                fail(f"updates[{i}] 至少要有 1 个来源链接（sources）")
            check_sources(srcs, f"updates[{i}]")
    scan = d.get("scan")
    if scan is not None:
        if not isinstance(scan.get("checked"), list) or not all(isinstance(x, str) for x in scan["checked"]):
            fail("scan.checked 必须是来源名称的数组")
        if not isinstance(scan.get("candidates"), int) or scan["candidates"] < len(items):
            fail("scan.candidates 必须是整数，且不少于收录条数")
    return d


def normalize_special(d):
    """校验一份专题。格式说明见 specials.md。"""
    for f in ("slug", "date", "title", "org", "cat", "createdAt", "summary", "highlights", "sources"):
        if d.get(f) in (None, "", []):
            fail(f"专题缺少字段 {f}")
    if not SLUG_RE.match(d["slug"]):
        fail("slug 只能用小写字母、数字和连字符，例如 openai-devday-2026")
    if not DATE_RE.match(d["date"]):
        fail("date 格式应为 YYYY-MM-DD（发布会开始当天，按东京时间（JST））")
    if d["cat"] not in CATS:
        fail(f"cat 只能是 {sorted(CATS)}")
    d["createdAt"] = normalize_created_at(d["createdAt"])
    if len(d["title"]) > 24:
        fail("title 请控制在 24 字以内")
    if len(d["summary"]) > 90:
        fail("summary 请控制在 90 字以内")
    hs = d["highlights"]
    if not isinstance(hs, list) or len(hs) < 2:
        fail("highlights 至少 2 条")
    for i, h in enumerate(hs):
        for f in ("title", "body", "score"):
            if h.get(f) in (None, ""):
                fail(f"highlights[{i}] 缺少 {f}")
        if not isinstance(h["score"], int) or not 1 <= h["score"] <= 10:
            fail(f"highlights[{i}].score 必须是 1–10 的整数")
    hs.sort(key=lambda h: -h["score"])
    for k in ("forYou", "availability"):
        if k in d and not (isinstance(d[k], list) and all(isinstance(x, str) for x in d[k])):
            fail(f"{k} 必须是字符串数组")
    check_sources(d["sources"], "sources")
    for i, h in enumerate(hs[:SPECIAL_TOP]):    # 最重要的三项各配一张小画面
        pick_art(h, f"highlights[{i}]")
    for h in hs[SPECIAL_TOP:]:
        h.pop("art", None)
    rotate_art(d, SPECIAL_ART)
    return d


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def rank_text(pos, tie):
    return f"并列第 {pos}" if tie else f"第 {pos}"


def normalize_model(d, force=False):
    """校验一张新模型卡，并算出名次。格式说明见 models.md。
    卡片回答一个问题：这款新模型在现有模型里排第几、怎么用上。尺子是 Arena 文本榜（真人盲测），不用厂商自测。"""
    for f in ("slug", "date", "name", "org", "createdAt", "self", "board", "use", "sources"):
        if d.get(f) in (None, "", []):
            fail(f"新模型卡缺少字段 {f}")
    if not SLUG_RE.match(d["slug"]):
        fail("slug 只能用小写字母、数字和连字符，例如 gemini-4-argon")
    if not DATE_RE.match(d["date"]):
        fail("date 格式应为 YYYY-MM-DD（模型发布当天，按东京时间（JST））")
    d["createdAt"] = normalize_created_at(d["createdAt"])
    if len(d["name"]) > 28:
        fail("name 请控制在 28 字以内")
    if "color" in d and not re.match(r"^#[0-9a-fA-F]{6}$", str(d["color"])):
        fail("color 是这款模型的官方品牌主题色，写成 #RRGGBB，例如 Claude 是 #D97757；拿不准就不写（默认黑色）")
    bd = d["board"]
    rows = bd.get("rows")
    if not bd.get("source") or not DATE_RE.match(str(bd.get("asof", ""))):
        fail("board 需要 source（榜单名称和版本）和 asof（取数日期 YYYY-MM-DD）")
    if not isinstance(rows, list) or not 6 <= len(rows) <= 10:
        fail("board.rows 要 6–10 行：榜上排在最前面的模型，每个模型一行（同一模型的不同档位只留最高分那一档）")
    names = [r.get("name") for r in rows]
    for i, r in enumerate(rows):
        if not r.get("name") or not num(r.get("score")):
            fail(f"board.rows[{i}] 需要 name 和 score")
    if len(set(names)) != len(names):
        fail("board.rows 里有重复的模型，同一模型只留最高分那一档")
    rows.sort(key=lambda r: -r["score"])
    for r in rows:
        r["rank"] = 1 + sum(1 for x in rows if x["score"] > r["score"])
    me = next((r for r in rows if r["name"] == d["self"]), None)
    if not me:
        fail("self 要和 board.rows 里这款新模型那一行的 name 完全一样")
    if d.get("sibling") and d["sibling"] not in names:
        fail("sibling（同一次发布的另一款）要和 board.rows 里的 name 完全一样；不在榜单前列就不写")
    pv = bd.get("prev")
    if pv is not None and (not pv.get("name") or not num(pv.get("score"))):
        fail("board.prev 是同一榜单上的上一代，需要 name 和 score；榜上没有就不写")
    tie = sum(1 for r in rows if r["score"] == me["score"]) > 1
    d["pos"], d["rankText"] = me["rank"], rank_text(me["rank"], tie)
    if me["rank"] > CARD_TOP and not force:
        fail(f"{d['self']} 排{d['rankText']}，没进前 {CARD_TOP}，按规则不出卡，照常写成新闻条目")
    use = d["use"]
    if not isinstance(use, list) or not 1 <= len(use) <= 2:
        fail("use 要 1–2 项：普通人最先能用上它的地方，例如 {\"where\":\"Gemini App\",\"value\":\"AI Pro 起\",\"note\":\"$19.99 / 月\"}")
    for i, u in enumerate(use):
        if not u.get("where") or not u.get("value") or len(u["where"]) > 12 or len(u["value"]) > 9 or len(u.get("note", "")) > 14:
            fail(f"use[{i}] 需要 where（在哪用，12 字以内）和 value（要什么订阅，9 字以内），note 可选（14 字以内，例如月费）")
    check_sources(d["sources"], "sources")
    key = lambda t: re.sub(r"[\s\-]", "", t).lower()
    rotate_art(d, MODEL_ART, [it.get("art") for x in load_all() if x["date"] == d["date"]
                              for it in x["items"] if key(d["name"]) in key(it["title"])])
    return d


def load_dir(folder):
    if not folder.exists():
        return []
    out = [json.loads(p.read_text(encoding="utf-8")) for p in folder.glob("*.json")]
    out.sort(key=lambda x: (x["date"], x["createdAt"]))
    return out


def load_specials():
    return load_dir(SPECIALS)


def load_models():
    return load_dir(MODELS)


def load_all():
    out = [json.loads(p.read_text(encoding="utf-8")) for p in ISSUES.glob("*.json")]
    out.sort(key=lambda x: x["key"], reverse=True)
    return out


def _brief(it):
    return {"cat": it["cat"], "title": it["title"], "tier": it["tier"]}


def _clip(text, n):
    """太长时停在 n 字以内的最后一个停顿处，读起来是完整的话。"""
    if len(text) <= n:
        return text
    cut = max(text.rfind(c, 0, n) for c in "。；，、")
    return text[:cut] + "。" if cut > n // 3 else text[:n - 1] + "…"


def _day_cat(issue, specials):
    """往期小封面的颜色，和当天封面一致：有专题用专题的，平时用头条的，只有模型卡的日子是 model。"""
    if specials:
        return specials[0]["cat"]
    if issue and issue["items"]:
        return next((it for it in issue["items"] if it["tier"] == "lead"), issue["items"][0])["cat"]
    return "model"


def _day_art(issue, specials, models):
    """往期那一格的造型，和当天封面一致。"""
    if specials:
        return specials[0].get("art") or SPECIAL_ART[0]
    if issue and issue["items"]:
        return next((it for it in issue["items"] if it["tier"] == "lead"), issue["items"][0]).get("art") or ART_DEFAULT
    return models[0].get("art") or MODEL_ART[0]


def rebuild():
    issues = {x["date"]: x for x in load_all()}          # 每天一期
    specials, models = load_specials(), load_models()
    sp_by_date, md_by_date = {}, {}
    for sp in specials:
        sp_by_date.setdefault(sp["date"], []).append(sp)
    for md in models:
        md_by_date.setdefault(md["date"], []).append(md)
    # 网页先读一份很小的日期目录，翻到哪天再加载那一天的文件，所有历史都能翻到
    days_dir = ROOT / "data" / "days"
    days_dir.mkdir(parents=True, exist_ok=True)
    index, pages = [], []
    for date in sorted(set(issues) | set(sp_by_date) | set(md_by_date)):
        x, sps, mds = issues.get(date), sp_by_date.get(date, []), md_by_date.get(date, [])
        day = [x] if x else []
        page = {"date": date, "issues": day, "specials": sps, "models": mds}
        pages.append(page)
        (days_dir / f"{date}.json").write_text(json.dumps(page, ensure_ascii=False, indent=1), encoding="utf-8")
        stamps = [y["createdAt"] for y in day + sps + mds]
        index.append({"date": date,
                      "headline": x["headline"] if x else (sps[0]["title"] if sps else f'{mds[0]["name"]} 发布'),
                      "cat": _day_cat(x, sps), "art": _day_art(x, sps, mds),
                      "updatedAt": max(stamps),
                      "count": len(x["items"]) if x else 0,
                      "specials": [{"slug": sp["slug"], "title": sp["title"]} for sp in sps],
                      "models": [{"slug": md["slug"], "name": md["name"]} for md in mds]})
    (ROOT / "data" / "index.json").write_text(
        json.dumps({"generatedAt": datetime.now(JST).isoformat(timespec="seconds"),
                    "cats": CATS_OUT, "dates": index}, ensure_ascii=False, indent=1), encoding="utf-8")

    search_index.build(pages, ROOT / "data" / "search")

    # 小组件数据：最新一天的头条和其余要闻。当天新写了模型卡或专题时，头条换成它。
    latest = {"date": None, "headline": "", "updatedAt": None, "count": 0, "lead": None, "items": []}
    newest = max(issues) if issues else ""
    last_sp = specials[-1] if specials else None
    # 新模型卡常常在发布后一两天、等榜单出分才补上，挂在发布那天；按写入时间找最新一张
    last_md = max(models, key=lambda m: m["createdAt"]) if models else None
    if last_md and last_md["createdAt"][:10] >= newest and (not last_sp or last_md["createdAt"][:10] >= last_sp["date"]):
        day = max(newest, last_md["date"])
        x = issues.get(day)
        u = last_md["use"][0]
        latest = {
            "date": day,
            "headline": x["headline"] if x else f'{last_md["name"]} 发布',
            "updatedAt": max([last_md["createdAt"]] + ([x["createdAt"]] if x else [])),
            "count": len(x["items"]) if x else 0,
            "lead": {"cat": "model", "art": last_md.get("art") or MODEL_ART[0], "title": f'{last_md["name"]}：网友投票{last_md["rankText"]} 名',
                     "summary": f'{u["where"]} {u["value"]}可用' + (f'（{u["note"]}）' if u.get("note") else ""),
                     "model": last_md["slug"], "date": last_md["date"]},
            "items": [_brief(it) for it in (x["items"] if x else [])][:5],
        }
    elif last_sp and last_sp["date"] >= newest:
        day = last_sp["date"]
        x = issues.get(day)
        items = x["items"] if x else []
        summ = last_sp["summary"]
        latest = {
            "date": day,
            "headline": last_sp["title"],
            "updatedAt": max([last_sp["createdAt"]] + ([x["createdAt"]] if x else [])),
            "count": len(items) + len(last_sp["highlights"]),
            "lead": {"cat": last_sp["cat"], "art": last_sp.get("art") or SPECIAL_ART[0], "title": last_sp["title"],
                     "summary": _clip(summ, 48), "special": last_sp["slug"]},
            "items": ([{"cat": last_sp["cat"], "title": h["title"], "tier": "must"} for h in last_sp["highlights"][:max(2, 5 - len(items))]] +
                      [_brief(it) for it in items])[:5],
        }
    elif issues:
        x = issues[newest]
        items = x["items"]                    # 写入时已按档位和分数排好
        lead = next((it for it in items if it["tier"] == "lead"), items[0])
        first = re.split(r"(?<=[。！？])", lead["body"])[0].strip()
        latest = {
            "date": newest,
            "headline": x["headline"],
            "updatedAt": x["createdAt"],
            "count": len(items),
            "lead": {"cat": lead["cat"], "art": lead.get("art") or ART_DEFAULT, "title": lead["title"],
                     "summary": lead.get("summary") or (first if len(first) <= 50 else first[:48] + "…")},
            "items": [_brief(it) for it in items if it is not lead][:5],
        }
    latest["cats"] = CATS_OUT
    (ROOT / "data" / "latest.json").write_text(json.dumps(latest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已重建：{len(issues)} 期、{len(specials)} 份专题、{len(models)} 张新模型卡，最新 {latest['date']}")


def main(argv):
    if not argv:
        fail(__doc__)
    if argv[0] == "--rebuild":
        return rebuild()
    if argv[0] == "--art":
        seen = recent_art()
        for name, what in ART.items():
            print(f"{name:<9}{what}" + (f"　［{seen[name][0]} {'头条' if seen[name][1] else '用过'}］" if name in seen else ""))
        return
    if argv[0] == "--exists":
        sys.exit(0 if (ISSUES / f"{argv[1]}.json").exists() else 1)
    if argv[0] == "--specials":
        for sp in load_specials():
            print(sp["slug"], sp["date"], sp["title"])
        return
    if argv[0] == "--special-exists":
        sys.exit(0 if (SPECIALS / f"{argv[1]}.json").exists() else 1)
    if argv[0] == "--models":
        for md in load_models():
            print(md["slug"], md["date"], md["name"])
        return
    if argv[0] == "--model-exists":
        sys.exit(0 if (MODELS / f"{argv[1]}.json").exists() else 1)
    if argv[0] == "--model":
        d = normalize_model(json.loads(Path(argv[1]).read_text(encoding="utf-8")), force="--force-rank" in argv)
        MODELS.mkdir(parents=True, exist_ok=True)
        dest = MODELS / f'{d["slug"]}.json'
        if dest.exists() and "--force" not in argv:
            fail(f'新模型卡 {d["slug"]} 已存在（要覆盖请加 --force）')
        dest.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"已写入 {dest.relative_to(ROOT)}")
        for r in d["board"]["rows"]:
            print(f'  {r["rank"]:>2}  {r["name"]}  {r["score"]}' + ("   ← 这款" if r["name"] == d["self"] else ""))
        print(f'  结论：{d["rankText"]}')
        return rebuild()
    if argv[0] == "--special":
        d = normalize_special(json.loads(Path(argv[1]).read_text(encoding="utf-8")))
        SPECIALS.mkdir(parents=True, exist_ok=True)
        dest = SPECIALS / f'{d["slug"]}.json'
        if dest.exists() and "--force" not in argv:
            fail(f'专题 {d["slug"]} 已存在（要覆盖请加 --force）')
        dest.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"已写入 {dest.relative_to(ROOT)}")
        return rebuild()
    if argv[0] == "--recent":
        n = int(argv[1]) if len(argv) > 1 else 3
        print("\n\n".join(brief_text(d) for d in load_all()[:n]))
        return
    raw = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    d = normalize(raw)
    check_repeated_updates(d)
    check_art_repeats(d)
    dest = ISSUES / f'{d["key"]}.json'
    if dest.exists() and "--force" not in argv:
        fail(f'{d["key"]} 已存在（要覆盖请加 --force）')
    dest.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已写入 {dest.relative_to(ROOT)}")
    rebuild()


if __name__ == "__main__":
    main(sys.argv[1:])
