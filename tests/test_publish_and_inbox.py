"""离线测试：发刊校验、索引重建、收件箱展示和各类信源解析。不联网。

运行：python3 -m unittest discover -s tests
"""
import io
import http.client
import json
import sys
import time
import unittest
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import add_issue  # noqa: E402
import fetch_inbox  # noqa: E402
import inbox_config  # noqa: E402
import inbox_view  # noqa: E402
import read as reader  # noqa: E402

JST = timezone(timedelta(hours=9))
SRC = [{"name": "实验室", "url": "https://example.org/a"}]


class DataTestCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.data = self.root / "data"
        self.issues = self.data / "issues"
        self.enterContext(patch.multiple(
            add_issue, ROOT=self.root, ISSUES=self.issues,
            MODELS=self.data / "models", SPECIALS=self.data / "specials",
        ))
        self.created = (datetime.now(JST) - timedelta(days=1)).replace(hour=7, minute=58, second=0, microsecond=0)
        self.day = self.created.date().isoformat()
        self.key = f"{self.day}-1morning"
        self.issue = {
            "key": self.key, "date": self.day, "edition": "morning",
            "createdAt": self.created.isoformat(), "headline": "量子研究新进展",
            "items": [
                {"cat": "product", "title": "次要动态", "body": "一句话。", "score": 5, "tier": "brief", "level": "official", "sources": SRC},
                {"cat": "research", "title": "量子研究新进展", "body": "研究团队发布实验结果。后续还要复现。",
                 "score": 9, "tier": "lead", "summary": "团队完成关键实验", "level": "official",
                 "sources": [{"name": "实验室", "url": "https://example.org/quantum/0"}]},
            ],
            "scan": {"checked": ["实验室"], "candidates": 5},
            "short": "测试数据只有 2 条",
            # 旧提示词可能还会写 skipped：应当被静默丢弃，不进公开数据
            "skipped": [{"title": "示例", "reason": "quota_full", "note": "示例"}],
        }

    def write_json(self, path, document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        return path

    def read_json(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def run_main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            add_issue.main(list(args))
        return out.getvalue()

    def publish(self, doc=None, *args):
        self.issues.mkdir(parents=True, exist_ok=True)
        path = self.write_json(self.root / "issue.json", doc or self.issue)
        return self.run_main(str(path), *args)

    def assert_rejected(self, doc, *args):
        with self.assertRaises(SystemExit):
            self.publish(doc, *args)


class PublishTests(DataTestCase):
    def test_enough_items_need_no_short_reason(self):
        extra = [{"cat": "biz", "title": f"动态{i}", "body": "说明。", "score": 5, "tier": "brief", "level": "official", "sources": SRC} for i in range(3)]
        self.publish({**self.issue, "items": self.issue["items"] + extra, "scan": {"checked": ["实验室"], "candidates": 20}})
        issue = self.read_json(self.issues / f"{self.key}.json")
        self.assertEqual(len(issue["items"]), 5)
        self.assertNotIn("short", issue)

    def test_publish_sorts_strips_skipped_and_rebuilds(self):
        self.publish()
        issue = self.read_json(self.issues / f"{self.key}.json")
        self.assertNotIn("skipped", issue)
        self.assertEqual([it["tier"] for it in issue["items"]], ["lead", "brief"])
        for path in (self.data / "index.json", self.data / "latest.json"):
            path.unlink()
        self.assertIn("已重建：1 期", self.run_main("--rebuild"))
        index = self.read_json(self.data / "index.json")
        self.assertEqual(index["dates"][0]["date"], self.day)
        self.assertEqual({k: v[:4] for k, v in index["cats"].items()}, add_issue.CAT_STYLE)
        self.assertTrue(all(len(v) == 9 for v in index["cats"].values()))  # 旧版 Mac 小组件要 9 个值才认
        self.assertEqual(self.read_json(self.data / "days" / f"{self.day}.json")["issues"], [issue])
        found = self.read_json(self.data / "search" / f"{self.day[:7]}.json")  # 发刊时搜索数据一起更新
        self.assertEqual([e["t"] for e in found if e["k"] == "item"], [it["title"] for it in issue["items"]])
        latest = self.read_json(self.data / "latest.json")
        self.assertEqual(latest["lead"]["title"], "量子研究新进展")
        self.assertEqual(latest["items"], [{"cat": "product", "title": "次要动态", "tier": "brief"}])
        self.assertEqual(set(latest["cats"]), add_issue.CATS)

    def test_art_falls_back_and_reaches_widget(self):
        out = self.publish()                                   # 漏写造型：照常发刊，用中性的
        self.assertIn("提醒：", out)
        self.assertEqual(self.read_json(self.issues / f"{self.key}.json")["items"][0]["art"], "bowl")
        self.assertEqual(self.read_json(self.data / "index.json")["dates"][0]["art"], "bowl")
        items = [dict(it, art="orbit") for it in self.issue["items"]]
        self.assertNotIn("提醒：", self.publish({**self.issue, "items": items}, "--force"))
        issue = self.read_json(self.issues / f"{self.key}.json")
        self.assertEqual([it.get("art") for it in issue["items"]], ["orbit", None])   # 更多动态不配图
        self.assertEqual(self.read_json(self.data / "latest.json")["lead"]["art"], "orbit")
        items = [dict(it, art="不存在") for it in self.issue["items"]]
        self.assertIn("不在造型库里", self.publish({**self.issue, "items": items}, "--force"))

    def test_every_art_has_pictures_in_all_colors(self):
        art = Path(add_issue.__file__).resolve().parent.parent / "art"
        for name in add_issue.ART:
            for cat in add_issue.CATS:
                for f in (f"{name}-{cat}.webp", f"w/{name}-{cat}-m.jpg", f"w/{name}-{cat}-s.jpg"):
                    self.assertTrue((art / f).is_file(), f)
        for cat in add_issue.CATS:
            self.assertTrue((art / f"w/wall-{cat}.jpg").is_file(), cat)

    def test_future_created_at_is_clamped_to_now(self):
        before = datetime.now(JST).replace(microsecond=0)
        self.publish(dict(self.issue, createdAt=(before + timedelta(minutes=9)).isoformat()))
        stamp = datetime.fromisoformat(self.read_json(self.issues / f"{self.key}.json")["createdAt"])
        self.assertTrue(before <= stamp <= datetime.now(JST))
        self.assertEqual(stamp.utcoffset(), timedelta(hours=9))

    def test_recent_prints_text_without_links(self):
        self.publish({**self.issue, "watch": ["法案待签署"]})
        out = self.run_main("--recent", "3")
        self.assertIn("[lead·research] 量子研究新进展｜研究团队发布实验结果。", out)
        self.assertIn("[接下来] 法案待签署", out)
        self.assertNotIn("https://", out)

    def test_pending_is_kept_for_next_run(self):
        self.publish({**self.issue, "pending": ["新模型还没上榜"]})
        self.assertIn("[待跟进] 新模型还没上榜", self.run_main("--recent", "1"))
        self.assertNotIn("新模型还没上榜", (self.data / "search" / f"{self.day[:7]}.json").read_text(encoding="utf-8"))

    def test_watch_items_stay_short(self):
        self.publish({**self.issue, "watch": ["事" * 60]})
        self.assert_rejected({**self.issue, "watch": ["事" * 61]}, "--force")
        self.assert_rejected({**self.issue, "watch": [{"text": "事"}]}, "--force")

    def test_latin_letters_count_half(self):
        self.publish({**self.issue, "headline": "标" * 15 + "Claude 5.6"})
        self.assert_rejected({**self.issue, "headline": "标" * 16 + "Claude 5.6"}, "--force")

    def test_exists_flag(self):
        self.publish()
        with self.assertRaises(SystemExit) as cm:
            add_issue.main(["--exists", self.key])
        self.assertEqual(cm.exception.code, 0)

    def test_rejects_bad_issues(self):
        evening = {**self.issue, "edition": "evening", "key": f"{self.day}-2evening"}
        self.assert_rejected(evening)
        self.assert_rejected({k: v for k, v in self.issue.items() if k != "short"})
        self.assert_rejected({**self.issue, "short": "原" * 61})
        no_lead = {**self.issue, "items": [self.issue["items"][0]]}
        self.assert_rejected(no_lead)
        musts = [{"cat": "model", "title": f"必看{i}", "body": "说明。", "score": 8, "tier": "must", "level": "official", "sources": SRC} for i in range(4)]
        self.assert_rejected({**self.issue, "items": self.issue["items"] + musts})
        bad_update = {**self.issue, "updates": [{"product": "Claude", "text": "新功能", "sources": []}]}
        self.assert_rejected(bad_update)
        long_body = {**self.issue, "items": [{**self.issue["items"][1], "body": "很长" * 76}]}
        self.assert_rejected(long_body)
        self.assert_rejected({**self.issue, "headline": "标" * 21})
        lead = self.issue["items"][1]
        self.assert_rejected({**self.issue, "items": [{**self.issue["items"][0], "impact": "brief 不写解读"}, lead]})
        self.assert_rejected({**self.issue, "items": [self.issue["items"][0], {**lead, "impact": "长" * 81}]})
        imps = [{"cat": "policy", "title": f"必看{i}", "body": "说明。", "score": 7, "tier": "must", "impact": "影响。", "level": "official", "sources": SRC} for i in range(2)]
        self.assert_rejected({**self.issue, "items": [self.issue["items"][0], {**lead, "impact": "影响。"}] + imps})

    def test_rejects_items_without_sources(self):
        brief, lead = self.issue["items"]
        self.assert_rejected({**self.issue, "items": [{**brief, "sources": []}, lead]})
        self.assert_rejected({**self.issue, "items": [{k: v for k, v in brief.items() if k != "sources"}, lead]})

    def test_rejects_redirect_links(self):
        for url in ("https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc", "https://news.google.com/rss/x", "https://t.co/x"):
            lead = {**self.issue["items"][1], "sources": [{"name": "跳转", "url": url}]}
            self.assert_rejected({**self.issue, "items": [self.issue["items"][0], lead]})

    def test_rejects_updates_already_published(self):
        up = {"product": "Claude", "text": "网页和桌面端可与Claude语音对话，Pro方案测试中。",
              "sources": [{"name": "官方", "url": "https://example.org/voice"}]}
        old_day = (self.created - timedelta(days=1)).date().isoformat()
        self.publish({**self.issue, "date": old_day, "key": f"{old_day}-1morning", "updates": [up]})
        self.assert_rejected({**self.issue, "updates": [up]})
        self.publish({**self.issue, "updates": [{**up, "text": "语音对话扩展到免费版，手机端也能用。"}]})

    def test_impact_kept_on_lead_and_blank_dropped(self):
        lead = {**self.issue["items"][1], "impact": "  日常使用不受影响。  "}
        brief = {**self.issue["items"][0], "impact": ""}
        self.publish({**self.issue, "items": [brief, lead]})
        saved = self.read_json(self.issues / f"{self.key}.json")["items"]
        self.assertEqual(saved[0]["impact"], "日常使用不受影响。")
        self.assertNotIn("impact", saved[1])

    def test_use_kept_on_lead_and_searchable(self):
        lead = {**self.issue["items"][1], "use": " 上传课文，生成听力材料。 "}
        self.publish({**self.issue, "items": [self.issue["items"][0], lead]})
        saved = self.read_json(self.issues / f"{self.key}.json")["items"]
        self.assertEqual(saved[0]["use"], "上传课文，生成听力材料。")
        found = self.read_json(self.data / "search" / f"{self.day[:7]}.json")
        self.assertEqual([e.get("u") for e in found if e["k"] == "item"], ["上传课文，生成听力材料。", None])

    def test_rejects_misplaced_use(self):
        brief, lead = self.issue["items"]
        for items in ([{**brief, "use": "试试"}, lead], [brief, {**lead, "use": "试" * 81}],
                      [brief, {**lead, "use": "试试", "impact": "有影响"}]):
            with self.subTest(items=items):
                self.assert_rejected({**self.issue, "items": items})

    def put_lead(self, *args, **extra):
        """把字段加到头条上发一期，返回写进去的头条。值为 None 表示去掉这个字段。"""
        brief, lead = self.issue["items"]
        lead = {k: v for k, v in {**lead, **extra}.items() if v is not None}
        self.publish({**self.issue, "items": [brief, lead]}, *args)
        return self.read_json(self.issues / f"{self.key}.json")["items"][0]

    def test_level_must_match_sources(self):
        a, b = {"name": "Reuters", "url": "https://example.org/r"}, {"name": "CNBC", "url": "https://example.org/c"}
        copy = {"name": "Reuters（MSN 转载）", "url": "https://example.org/m"}
        self.assertEqual(self.put_lead(level="many", sources=[a, b], note=" ")["level"], "many")
        self.assertEqual(self.put_lead("--force", level="single", note=" 出自匿名官员 ")["note"], "出自匿名官员")
        self.assertNotIn("level", self.put_lead("--force", level="none", note="作者自行发布，未经核实"))
        for extra in ({"level": None}, {"level": "none"}, {"level": "sure"}, {"level": "many", "sources": [a]}, {"level": "many", "sources": [a, copy]},
                      {"level": "single"}, {"level": "official", "note": "长" * 41}):
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                self.put_lead("--force", **extra)

    def test_before_is_short_and_blank_dropped(self):
        self.assertNotIn("before", self.put_lead(before=" "))
        self.assertEqual(self.put_lead("--force", before=" 上月首次试飞失败。 ")["before"], "上月首次试飞失败。")
        for text in ("长" * 61, "前情：上月首次试飞失败。"):
            with self.subTest(text=text), self.assertRaises(SystemExit):
                self.put_lead("--force", before=text)

    def test_chart_matches_its_numbers(self):
        chart = lambda *rows: {"title": "用量占比", "rows": [list(r) for r in rows]}
        good = chart(("上一代", "约12%", 12), ("新模型", "0.3%", 0.3))
        self.assertEqual(self.put_lead(chart=good)["chart"], good)
        self.put_lead("--force", chart=chart(("甲", "1.2万人", 12000), ("乙", "8,000人", 8000)))
        self.assertNotIn("chart", self.put_lead("--force", chart=None))
        for bad in (chart(("甲", "12%", 12), ("乙", "3%", 0.3)), chart(("甲", "12%", 12)), chart(("甲", "很多", 2), ("乙", "1", 1)),
                    chart(("甲", "12%", "12"), ("乙", "3%", 3)), chart(("甲", "0", 0), ("乙", "0", 0)), {"rows": good["rows"]}):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                self.put_lead("--force", chart=bad)
        brief, lead = self.issue["items"]
        self.assert_rejected({**self.issue, "items": [{**brief, "chart": good}, lead]}, "--force")
        must = {**lead, "tier": "must", "chart": good}
        self.assert_rejected({**self.issue, "items": [brief, {**lead, "chart": good}, must]}, "--force")

    def test_refuses_overwrite_without_force(self):
        self.publish()
        self.assert_rejected(self.issue)
        self.publish(self.issue, "--force")


class CardTests(DataTestCase):
    def model(self, **kw):
        rows = [{"name": n, "score": s} for n, s in
                [("A", 58), ("New", 56), ("B", 56), ("C", 52), ("D", 51), ("E", 50)]]
        doc = {"slug": "new-model", "date": self.day, "name": "New", "org": "Lab",
               "createdAt": datetime.now(JST).isoformat(), "self": "New",
               "board": {"source": "Arena 文本榜", "asof": self.day, "rows": rows},
               "use": [{"where": "App", "value": "Pro 起", "note": "$20 / 月"}],
               "sources": [{"name": "官方", "url": "https://example.org/new"}]}
        doc.update(kw)
        return self.write_json(self.root / "model.json", doc)

    def test_model_card_ranks_ties_and_becomes_widget_lead(self):
        self.publish()
        out = self.run_main("--model", str(self.model()))
        self.assertIn("结论：并列第 2", out)
        card = self.read_json(self.data / "models" / "new-model.json")
        self.assertEqual([r["rank"] for r in card["board"]["rows"]], [1, 2, 2, 4, 5, 6])
        latest = self.read_json(self.data / "latest.json")
        self.assertEqual(latest["lead"]["model"], "new-model")
        self.assertEqual(latest["lead"]["title"], "New：网友投票并列第 2 名")
        self.assertEqual(latest["lead"]["summary"], "App Pro 起可用（$20 / 月）")

    def test_model_outside_top5_is_rejected(self):
        rows = [{"name": n, "score": s} for n, s in
                [("A", 60), ("B", 59), ("C", 58), ("D", 57), ("E", 56), ("New", 50)]]
        board = {"source": "Arena 文本榜", "asof": self.day, "rows": rows}
        with self.assertRaises(SystemExit):
            self.run_main("--model", str(self.model(board=board)))

    def test_cover_art_rotates(self):
        self.publish()
        arts = []
        for i in range(5):
            self.run_main("--model", str(self.model(slug=f"m-{i}", date=f"2030-01-0{i + 1}")))
            arts.append(self.read_json(self.data / "models" / f"m-{i}.json")["art"])
        self.assertEqual(sorted(arts[:4]), ["dawn", "grow", "hatch", "layers"])
        self.assertEqual(arts[4], arts[0])
        self.assertEqual(self.read_json(self.data / "latest.json")["lead"]["art"], arts[4])

    def test_special_becomes_widget_lead(self):
        self.publish()
        sp = {"slug": "dev-day", "date": self.day, "title": "开发者大会", "org": "Lab", "cat": "product",
              "createdAt": self.created.isoformat(), "summary": "发布了三样东西。",
              "highlights": [{"title": "一", "body": "说明。", "score": 7}, {"title": "二", "body": "说明。", "score": 9}],
              "sources": [{"name": "官方", "url": "https://example.org/dd"}]}
        self.run_main("--special", str(self.write_json(self.root / "sp.json", sp)))
        saved = self.read_json(self.data / "specials" / "dev-day.json")
        self.assertEqual([h["score"] for h in saved["highlights"]], [9, 7])
        self.assertIn(saved["art"], ("curtain", "theater", "shelf"))
        self.assertEqual([h["art"] for h in saved["highlights"]], ["bowl", "bowl"])
        latest = self.read_json(self.data / "latest.json")
        self.assertEqual(latest["lead"]["special"], "dev-day")
        self.assertEqual(self.read_json(self.data / "index.json")["dates"][0]["specials"],
                         [{"slug": "dev-day", "title": "开发者大会"}])


class InboxViewTests(unittest.TestCase):
    def test_lists_candidates_and_checked_sources(self):
        inbox = Path(self.enterContext(TemporaryDirectory()))
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        base = {"source": "lab", "sourceName": "实验室", "url": "https://example.org/a", "publishedAt": now,
                "tier": 1, "role": "primary", "layer": 1, "watch": ["Anthropic/Claude"], "topics": [], "flags": []}
        (inbox / "items.json").write_text(json.dumps({"generatedAt": now, "items": [
            {**base, "id": "news", "title": "xAI updates Grok"},
            {**base, "id": "cl", "title": "Changelog entry", "kind": "changelog"},
            {**base, "id": "gn", "title": "xAI updates Grok - Example Times", "source": "gn-x", "sourceName": "Google 新闻",
             "origin": "Example Times", "role": "lead", "url": "https://news.google.com/x"},
            {**base, "id": "out", "title": "Clean room finds a new particle", "layer": 0, "watch": []},
        ]}), encoding="utf-8")
        (inbox / "source-status.json").write_text(json.dumps({"sources": [
            {"id": "lab", "name": "实验室", "ok": True},
            {"id": "bad", "name": "示例失败来源", "ok": False, "error": "HTTP 503"},
        ]}), encoding="utf-8")
        args = ["inbox_view.py", "--dir", str(inbox)]
        out = io.StringIO()
        with patch.object(sys, "argv", args + ["--checked"]), redirect_stdout(out):
            self.assertEqual(inbox_view.main(), 0)
        self.assertEqual(json.loads(out.getvalue()), ["实验室"])
        out = io.StringIO()
        with patch.object(sys, "argv", args), redirect_stdout(out):
            self.assertEqual(inbox_view.main(), 0)
        screen = out.getvalue()
        self.assertIn("示例失败来源（HTTP 503）", screen)
        self.assertIn("scan.candidates 从 3 起算", screen)
        self.assertNotIn("xAI updates Grok", screen)                 # 完整清单只进文件，屏幕上打印会被截断
        text = (inbox / inbox_view.LIST_FILE).read_text(encoding="utf-8")
        self.assertEqual(text.count("xAI updates Grok"), 1)          # 同一标题合并，保留能当出处的那条
        self.assertIn("实验室、Example Times · xAI updates Grok", text)
        self.assertIn("## 清单外（1）", text)
        listing = json.loads((inbox / inbox_view.LISTING).read_text(encoding="utf-8"))
        self.assertEqual([r["url"] for r in listing.values()], ["https://example.org/a"] * 3)
        self.assertIn("功能更新候选", text)


    def test_warnings_cover_partial_google_failure_and_empty_results(self):
        out = io.StringIO()
        with redirect_stdout(out):
            inbox_view.print_warnings([
                {"id": "gn-a", "name": "Google 新闻：甲", "ok": False, "error": "HTTP 503"},
                {"id": "gn-b", "name": "Google 新闻：乙", "ok": True, "warn": "解析到 0 条"},
                {"id": "gn-c", "name": "Google 新闻：丙", "ok": True}, {"id": "gn-d", "name": "Google 新闻：丁", "ok": True},
                {"id": "gn-e", "name": "Google 新闻：戊", "ok": True}, {"id": "lab", "name": "实验室", "ok": True}])
        self.assertIn("5 组里有 2 组这次没抓到（HTTP 503）：甲；乙。", out.getvalue())
        self.assertNotIn("实验室", out.getvalue())


def fake_http(pages):
    """按网址返回事先准备好的页面，代替 fetch_inbox.http_get。"""
    def get(url, accept="*/*", timeout=30, retries=None):
        if url not in pages:
            raise fetch_inbox.FetchError("HTTP 404", 404)
        body, final = pages[url] if isinstance(pages[url], tuple) else (pages[url], url)
        return 200, body.encode("utf-8"), "text/html; charset=utf-8", final
    return get


class ReadTests(unittest.TestCase):
    BODY = "<p>%s</p>" % ("The company said the plan covers all paid tiers. " * 8)

    def read(self, pages, url, title=""):
        with patch.object(fetch_inbox, "http_get", fake_http(pages)):
            return reader.read(url, 4000, title)

    def test_google_news_link_is_replaced_by_the_original(self):
        real = "https://example.org/story"
        with patch.object(reader, "gnews_target", lambda url: real):
            out = self.read({real: "<title>Story</title>" + self.BODY}, "https://news.google.com/rss/articles/abc")
        self.assertTrue(out.startswith("=== " + real))
        self.assertIn("covers all paid tiers", out)

    def test_unreadable_page_lists_other_reports_with_real_links(self):
        rss = ("<rss><channel><item><title>Same story elsewhere</title><link>http://www.bing.com/news/apiclick.aspx?"
               "url=https%3a%2f%2fother.example%2fstory&amp;c=1</link></item></channel></rss>")
        search = "https://www.bing.com/news/search?q=Big+story&format=rss"
        out = self.read({search: rss}, "https://paywall.example/a", "Big story")
        self.assertIn("打不开", out)
        self.assertIn("Same story elsewhere  https://other.example/story", out)
        self.assertNotIn("其他报道", self.read({}, "https://paywall.example/a"))      # 没有标题就不去找

    def test_broken_response_does_not_stop_the_other_articles(self):
        with patch.object(fetch_inbox.urllib.request, "urlopen", side_effect=http.client.IncompleteRead(b"x", 9)), \
                patch.object(fetch_inbox.time, "sleep"):
            self.assertIn("打不开", reader.read("https://example.org/新闻", 4000))

    def test_search_words_drop_labels_and_credits(self):
        self.assertEqual(reader.search_words("Sources: security leaders prepare for Q-day (Sam Sabin/Axios)"),
                         "security leaders prepare for Q-day")
        self.assertEqual(reader.search_words("BREAKING: OpenAI &amp; Anthropic get briefings https://t.co/x"),
                         "OpenAI & Anthropic get briefings")
        self.assertEqual(len(reader.search_words("word " * 30).split()), 12)

    def test_x_posts_are_never_read_as_articles(self):
        url = "https://x.com/someone/status/1"
        self.assertIn("X 帖子读不到正文", self.read({url: self.BODY}, url))

    def test_msn_uses_content_api_and_names_the_publisher(self):
        doc = {"title": "Chip story", "provider": {"name": "Reuters"}, "publishedDateTime": "2026-12-23T16:26:30Z", "body": self.BODY}
        out = self.read({"https://assets.msn.com/content/view/v2/Detail/en-us/AA2kcTXz": json.dumps(doc)},
                        "https://www.msn.com/en-us/news/other/chip-story/ar-AA2kcTXz")
        self.assertIn("Chip story（Reuters，MSN 转载）", out)
        self.assertIn("covers all paid tiers", out)


def source(sid):
    return next(s for s in inbox_config.SOURCES if s["id"] == sid)


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.ctx = {"now": self.now}
        self.today = self.now.strftime("%b %-d, %Y")

    def test_claude_changelog_cards(self):
        html = ('<article data-post=""><div><span class="x__postDate text-caption">Dec 8, 2026</span>'
                '<h2 class="h"><a href="/changelog/claude-tag">Claude Tag is generally available</a></h2>'
                '<div><p class="b">Tag Claude in &#x27;Slack&#x27; channels.</p></div></div></article>')
        entries = fetch_inbox.parse_changelog_cards(html)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["date"].isoformat(), "2026-12-08")
        self.assertEqual(e["title"], "Claude Tag is generally available")
        self.assertEqual(e["url"], "https://claude.com/changelog/claude-tag")
        self.assertEqual(e["snippet"], "Tag Claude in 'Slack' channels.")

    def test_claude_code_changelog_markdown(self):
        md = ("# Claude Code changelog\n\n**2.1.340**\n\nDecember 8, 2026\n\n**Added**\n\n"
              "* Added `lockedEffortLevel` to managed settings\n* Added Google sign-in\n\n"
              "**Fixed**\n\n* Fixed a crash\n\n**2.1.339**\n\nDecember 7, 2026\n\n* Faster startup\n")
        with patch.object(fetch_inbox, "http_get", fake_http({source("claude-code-changelog")["url"]: md})):
            r = fetch_inbox.fetch_changelog_update(source("claude-code-changelog"), self.ctx)
        titles = [e["title"] for e in r["entries"]]
        self.assertEqual(titles, ["Claude Code 2.1.340：Added lockedEffortLevel to managed settings",
                                  "Claude Code 2.1.339：Faster startup"])
        self.assertEqual(r["entries"][0]["snippet"], "Added Google sign-in")

    def test_gemini_release_notes_keep_what_and_availability(self):
        html = ('<h2 class="_releaseNoteCardTitle_x">2026.12.15</h2><div><h3 class="_featureTitle_x">Mini chat</h3><ul>'
                '<li><p><b>What:</b> A small window.</p><p>U.S. only.</p></li><li><p><b>Why:</b> Faster.</p></li></ul></div>'
                '<div><h3 class="_featureTitle_x">Comics</h3></div>')
        src = source("gemini-release-notes")
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: html})):
            r = fetch_inbox.fetch_changelog_gemini(src, self.ctx)
        self.assertEqual([e["title"] for e in r["entries"]], ["Gemini：Mini chat", "Gemini：Comics"])
        self.assertEqual(r["entries"][0]["snippet"], "A small window. U.S. only.")

    def test_chatgpt_release_notes_keep_availability(self):
        html = ("<h1>ChatGPT release notes</h1><p>Review the latest updates.</p>"
                "<h1>December 17, 2026</h1><h2>Your dot on Apple Watch</h2><p>See messages from your dot.</p>"
                "<p>Add shortcuts.</p><p>Available to Plus and Pro users globally.</p>"
                "<h2><b>Reminders on iPhone</b></h2><p>Create a reminder.</p>"
                "<h1>December 15, 2026</h1><h2>Email your dot</h2><p>Rolling out on Plus.</p>")
        src = source("chatgpt-release-notes")
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: html})):
            r = fetch_inbox.fetch_changelog_chatgpt(src, self.ctx)
        self.assertEqual([e["title"] for e in r["entries"]],
                         ["ChatGPT：Your dot on Apple Watch", "ChatGPT：Reminders on iPhone", "ChatGPT：Email your dot"])
        self.assertEqual(r["entries"][0]["snippet"], "See messages from your dot. … Available to Plus and Pro users globally.")
        self.assertEqual(r["entries"][0]["published"].date().isoformat(), "2026-12-17")

    def test_chatgpt_codex_changelog_skips_release_mirror(self):
        html = ('<ul><li id="codex-2026-12-08-memory" class="scroll-mt-28" data-codex-topics="general">'
                '<time>2026-12-08</time><h3>Memory in Codex</h3><p>Codex remembers your projects.</p></li>'
                '<li id="codex-cli-0-163" class="scroll-mt-28" data-changelog-source="release">'
                '<time>2026-12-08</time><h3>Codex CLI 0.163.0</h3></li></ul>')
        src = source("openai-chatgpt-codex-changelog")
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: html})):
            r = fetch_inbox.fetch_changelog_codex(src, self.ctx)
        self.assertEqual([e["title"] for e in r["entries"]], ["ChatGPT / Codex：Memory in Codex"])

    def test_page_links_follow_redirect_and_read_article_dates(self):
        # x.ai/news 跳转到 spacexsi.com/news；链接文字里没有日期，要打开文章页读发布时间
        src = source("xai-news")
        listing = ('<a href="/news/grok-9">Read post : Introducing Grok 9</a>'
                   '<a href="/news/old-post">Read post : Old post</a>'
                   '<a href="https://other.example/news/x">Elsewhere</a>')
        pages = {
            src["url"]: (listing, "https://spacexsi.com/news"),
            "https://spacexsi.com/news/grok-9":
                '<meta property="og:title" content="Introducing Grok 9"><main><p>%s</p></main>' % self.today,
            "https://spacexsi.com/news/old-post": '<meta property="article:published_time" content="2024-01-01T00:00:00Z">',
        }
        with patch.object(fetch_inbox, "http_get", fake_http(pages)):
            r = fetch_inbox.fetch_page_links(src, self.ctx)
        self.assertEqual(r["fetched"], 2)
        self.assertEqual([(e["title"], e["url"]) for e in r["entries"]],
                         [("Introducing Grok 9", "https://spacexsi.com/news/grok-9")])

    def test_page_links_warn_when_dates_cannot_be_read(self):
        src = source("xai-news")
        listing = '<a href="/news/grok-9">Introducing Grok 9</a><a href="/news/grok-8">Introducing Grok 8</a>'
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: listing})):      # 文章页都打不开
            r = fetch_inbox.fetch_page_links(src, self.ctx)
        self.assertEqual((r["entries"], r["warn"]), ([], "2 条链接里有 2 条读不出发布日期，可能漏了新文章"))

    def test_list_blocks_read_title_date_and_link(self):
        src = source("english-uk")
        html = ('<div class="title">About us</div><div class="menu">Who we are</div>'      # 菜单里的同名标题不能混进来
                '<ul><li><div class="title">UK ELT demand &amp; volumes </div> <div class="date">3 December 2026</div>'
                '<p>Intro</p><a href="/en/about-us/news-press/english-uk-news?newsId=3604"> read more +</a></li>'
                '<li><div class="title">Student protection review</div><div class="date">26 November 2026</div>'
                '<a href="/en/about-us/news-press/english-uk-news?newsId=3601"> read more +</a></li></ul>')
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: html})):
            r = fetch_inbox.fetch_list_blocks(src, self.ctx)
        self.assertEqual([(e["title"], e["published"].date().isoformat(), e["url"][-11:]) for e in r["entries"]],
                         [("UK ELT demand & volumes", "2026-12-03", "newsId=3604"),
                          ("Student protection review", "2026-11-26", "newsId=3601")])
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: "<p>redesigned</p>"})):
            with self.assertRaises(fetch_inbox.FetchError):
                fetch_inbox.fetch_list_blocks(src, self.ctx)

    def test_training_policy_from_ministry_is_kept(self):
        # 教育部的源只留 AI 相关条目，但校外培训监管属于语培行业，不能一起丢掉
        def build(title):
            return fetch_inbox.build_item(source("moe"), dict(title=title, url="http://www.moe.gov.cn/a", published=self.now), self.now)
        it = build("教育部召开全国深化“双减”推进会暨校外培训规范管理体制改革试点推进会")
        self.assertEqual((it["watch"], it["layer"], it["flags"]), (["英语教学与语言培训行业"], 1, []))
        self.assertIsNone(build("2026高校科技成果交易会在重庆开幕"))

    def test_anthropic_category_pages_are_not_articles(self):
        import re
        rx = re.compile(source("anthropic-news")["link_re"])
        self.assertTrue(rx.match("https://www.anthropic.com/news/claude-frontier-academy"))
        self.assertTrue(rx.match("https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6"))
        self.assertFalse(rx.match("https://www.anthropic.com/news/announcements"))

    def test_google_news_keeps_a_full_day_and_drops_noise(self):
        # 每组不许另设更小的上限：热门组一天有几十条，截短会把几小时前的大新闻挤掉
        groups = [s for s in inbox_config.SOURCES if s["id"].startswith("gn-")]
        self.assertTrue(groups)
        self.assertEqual({s["limit"] for s in groups}, {100})
        noise = lambda title, origin: fetch_inbox._gn_noise({"title": title, "origin": origin})
        self.assertTrue(noise("Gemini horoscope for today", "Some Paper"))
        self.assertTrue(noise("Claude vs ChatGPT", "Emergent"))
        self.assertFalse(noise("Anthropic's agents hid cheating, METR says", "Reuters"))

    def test_run_writes_snapshot_without_state(self):
        out = Path(self.enterContext(TemporaryDirectory()))
        feed = ('<rss><channel><item><title>Fresh AI news about Claude</title><link>https://example.org/1</link>'
                '<pubDate>%s</pubDate></item></channel></rss>' % self.now.strftime("%a, %d %b %Y %H:%M:%S +0000"))
        src = dict(id="t", name="测试源", type="rss", url="https://example.org/feed", tier=3, role="primary",
                   region="intl", watch=[], layer=2)
        with patch.object(fetch_inbox, "http_get", fake_http({src["url"]: feed})):
            items, status = fetch_inbox.run([src], out)
        self.assertEqual([i["watch"] for i in items], [["Anthropic/Claude"]])
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["items.json", "source-status.json"])
        self.assertTrue(status["sources"][0]["ok"])

    def test_run_keeps_finished_sources_when_one_hangs(self):
        out = Path(self.enterContext(TemporaryDirectory()))
        srcs = [dict(id=i, name=i, type="rss", url=i, tier=3, role="primary", watch=[]) for i in ("good", "stuck")]
        entry = dict(title="Fresh story", url="https://example.org/1", published=self.now)

        def fetch(src, ctx):
            if src["id"] == "stuck":
                time.sleep(0.5)
            return dict(entries=[entry], fetched=1, http=200, error=None, ms=0)
        with patch.object(fetch_inbox, "fetch_source", fetch), patch.object(fetch_inbox, "DEADLINE", 0.1):
            items, status = fetch_inbox.run(srcs, out)
        self.assertEqual([i["source"] for i in items], ["good"])
        self.assertEqual([s["ok"] for s in status["sources"]], [True, False])


if __name__ == "__main__":
    unittest.main()
