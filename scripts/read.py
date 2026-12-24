#!/usr/bin/env python3
"""读网页原文，核实新闻时用。一次可以给多篇，并行抓取。

用法：
  python3 scripts/read.py 12 45                    # 用 inbox_view.py 列出的编号
  python3 scripts/read.py URL [URL ...]            # 每篇打印标题、发布时间和正文前 4000 字
  python3 scripts/read.py --chars 8000 URL         # 多读一些

直接给原文，不经过摘要：数字、适用的订阅和地区这类限制不会在转述里丢掉。
谷歌新闻的编号会先换成原文地址。付费墙、拦截机器人的网站（如 Reuters、Axios）和 X 帖子读不到时，
列出其他媒体对同一标题的报道，挑一篇接着读；都不行再用搜索或 WebFetch。
"""
import argparse
import concurrent.futures as cf
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_inbox as F  # noqa: E402
from inbox_view import INBOX, LISTING  # noqa: E402

MIN_PARA = 40      # 更短的多半是导航、按钮和图注
GNEWS = "news.google.com"


def article_text(html_text):
    body = re.sub(r"(?is)<(script|style|nav|header|footer|svg|aside)\b.*?</\1>", " ", html_text)
    paras, seen = [], set()
    for tag, raw in re.findall(r"(?is)<(p|h1|h2|h3|li|td)\b[^>]*>(.*?)</\1>", body):
        t = F.strip_html(raw)
        if t in seen or len(t) < (15 if re.search(r"[一-鿿]", t) or tag.lower().startswith("h") else MIN_PARA):
            continue
        seen.add(t)
        paras.append(t)
    return "\n".join(paras)


def gnews_target(url):
    """谷歌新闻的跳转地址换成原文地址。谷歌没有公开接口，用的是它网页自己的请求，随时可能失效，失败返回 None。"""
    aid = urllib.parse.urlsplit(url).path.split("/")[-1]
    try:
        page = F.http_get("https://%s/rss/articles/%s" % (GNEWS, aid), accept="text/html", retries=0)[1].decode("utf-8", "replace")
        sig, ts = re.search(r'data-n-a-sg="([^"]+)"', page), re.search(r'data-n-a-ts="(\d+)"', page)
        req = ["garturlreq", [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None, None, 0, 1],
                              "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0], aid, int(ts[1]), sig[1]]
        data = urllib.parse.urlencode({"f.req": json.dumps([[["Fbv4je", json.dumps(req)]]])}).encode()
        r = urllib.request.Request("https://%s/_/DotsSplashUi/data/batchexecute" % GNEWS, data=data,
                                   headers={"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8", "User-Agent": F.C.USER_AGENT})
        with urllib.request.urlopen(r, timeout=20) as resp:
            answer = json.loads(json.loads(resp.read().decode("utf-8").split("\n", 2)[2])[0][2])
        return answer[1] if str(answer[1]).startswith("http") else None
    except Exception:      # 格式变了就退回按标题找
        return None


def search_words(title):
    """标题里拿来搜索的部分：去掉「BREAKING:」「Sources:」「@某人：」这类开头和结尾括号里的出处，只留前 12 个词，太长搜不到。"""
    t = re.sub(r"https?://\S+|\s*\([^()]*\)\s*$", "", html.unescape(title)).strip()
    t = re.sub(r"^(@\w+：|(breaking|just in|sources?|exclusive|scoop|investigation):)\s*", "", t, flags=re.I)
    return " ".join(t.split()[:12])


def other_reports(title):
    """按标题在必应新闻里找别家的报道，返回「标题 网址」。"""
    url = "https://www.bing.com/news/search?" + urllib.parse.urlencode(dict(q=search_words(title), format="rss"))
    try:
        entries = F.parse_feed(F.http_get(url, accept="*/*", retries=0)[1])
    except Exception:
        return []
    out = []
    for e in entries[:5]:
        real = urllib.parse.parse_qs(urllib.parse.urlsplit(e["url"]).query).get("url", [e["url"]])[0]
        out.append("%s  %s" % (e["title"], real))
    return out


def msn_article(url):
    """MSN 的正文由脚本加载，直接取它的内容接口。这里常有 Reuters 等付费墙媒体的全文转载。"""
    m = re.search(r"/ar-(AA\w+)", url)
    if not m:
        return None
    try:
        d = json.loads(F.http_get("https://assets.msn.com/content/view/v2/Detail/en-us/" + m[1], accept="application/json", retries=0)[1])
        text = article_text(d["body"]) or F.strip_html(d["body"])
    except Exception:
        return None
    return "%s（%s，MSN 转载）" % (d.get("title", ""), (d.get("provider") or {}).get("name", "来源不明")), d.get("publishedDateTime", ""), text


def show(url, title, published, text, chars):
    more = "\n…（全文 %d 字，用 --chars 读更多）" % len(text) if len(text) > chars else ""
    return "=== %s\n%s · %s\n%s%s" % (url, title, published or "时间不明", text[:chars], more)


def failed(url, why, title):
    rows = ["=== %s" % url, "⚠ %s" % why]
    if title:
        found = other_reports(title)
        rows.append("标题：%s" % title)
        rows += ["其他报道："] + ["  " + x for x in found] if found else ["没找到别家报道，用标题搜索"]
    return "\n".join(rows)


def read(url, chars, title=""):
    if GNEWS in url:
        real = gnews_target(url)
        if not real:
            return failed(url, "谷歌新闻的跳转地址没换出原文", title)
        url = real
    if re.match(r"https?://(www\.)?(x|twitter)\.com/", url):
        return failed(url, "X 帖子读不到正文", title)
    if "www.msn.com/" in url:
        got = msn_article(url)
        return show(url, *got, chars) if got and got[2] else failed(url, "MSN 没给出正文", title)
    try:
        _, data, ctype, final = F.http_get(url, accept="text/html,*/*", timeout=25, retries=0)
    except F.FetchError as e:
        return failed(url, "打不开：%s" % e, title)
    page = F.decode_html(data, ctype)
    meta, text = F.page_meta(page), article_text(page)
    if len(text) < 200:
        return failed(final, "没读到正文（可能是付费墙、视频或需要脚本渲染）", title)
    pub = meta["published"]
    return show(final, meta["title"], F.iso(pub) if pub else "", text, chars)


def main():
    ap = argparse.ArgumentParser(description="读网页原文")
    ap.add_argument("urls", nargs="+", metavar="编号或网址")
    ap.add_argument("--chars", type=int, default=4000)
    args = ap.parse_args()
    try:
        listing = json.loads((INBOX / LISTING).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        listing = {}

    def one(arg):
        if not arg.isdigit():
            return read(arg, args.chars)
        row = listing.get(arg)
        return read(row["url"], args.chars, row["title"]) if row else "=== %s\n⚠ 没有这个编号，先运行 inbox_view.py" % arg

    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for out in ex.map(one, args.urls):
            print(out + "\n")


if __name__ == "__main__":
    main()
