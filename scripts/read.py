#!/usr/bin/env python3
"""读网页原文，核实新闻时用。一次可以给多个网址，并行抓取。

用法：
  python3 scripts/read.py URL [URL ...]            # 每篇打印标题、发布时间和正文前 4000 字
  python3 scripts/read.py --chars 8000 URL         # 多读一些

直接给原文，不经过摘要：数字、适用的订阅和地区这类限制不会在转述里丢掉。
付费墙、拦截机器人的网站（如 Reuters、Axios）会失败，改用 WebFetch 或换一家来源。
"""
import argparse
import concurrent.futures as cf
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_inbox as F  # noqa: E402

MIN_PARA = 40      # 更短的多半是导航、按钮和图注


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


def read(url, chars):
    try:
        _, data, ctype, final = F.http_get(url, accept="text/html,*/*", timeout=25, retries=0)
    except F.FetchError as e:
        return "=== %s\n⚠ 打不开：%s" % (url, e)
    page = F.decode_html(data, ctype)
    meta, text = F.page_meta(page), article_text(page)
    if len(text) < 200:
        return "=== %s\n⚠ 没读到正文（可能是付费墙或需要脚本渲染）" % final
    pub = meta["published"]
    more = "\n…（全文 %d 字，用 --chars 读更多）" % len(text) if len(text) > chars else ""
    return "=== %s\n%s · %s\n%s%s" % (final, meta["title"], F.iso(pub) if pub else "时间不明", text[:chars], more)


def main():
    ap = argparse.ArgumentParser(description="读网页原文")
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--chars", type=int, default=4000)
    args = ap.parse_args()
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for out in ex.map(lambda u: read(u, args.chars), args.urls):
            print(out + "\n")


if __name__ == "__main__":
    main()
