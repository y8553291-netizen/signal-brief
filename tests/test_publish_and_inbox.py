import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import add_issue
import fetch_inbox
import inbox_view

JST = timezone(timedelta(hours=9))


class PublishAndInboxTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.issues = self.root / "data" / "issues"
        self.inbox = self.root / "data" / "inbox"
        self.enterContext(patch.multiple(
            add_issue, ROOT=self.root, ISSUES=self.issues,
            MODELS=self.root / "data" / "models", SPECIALS=self.root / "data" / "specials",
        ))
        self.created = (datetime.now(JST) - timedelta(days=1)).replace(hour=7, minute=58, second=0, microsecond=0)
        self.day = self.created.date().isoformat()
        self.key = f"{self.day}-1morning"
        self.issue = {
            "key": self.key, "date": self.day, "edition": "morning",
            "createdAt": self.created.isoformat(), "headline": "量子研究新进展",
            "items": [{
                "cat": "research", "title": "量子研究新进展", "body": "研究团队发布实验结果。",
                "score": 9, "tier": "lead", "summary": "团队完成关键实验",
                "sources": [{"name": "实验室", "url": "https://example.org/quantum/0"}],
            }],
            "scan": {"checked": ["实验室"], "candidates": 5},
            # 旧提示词可能还会写 skipped：应当被静默丢弃，不进公开数据
            "skipped": [{"title": "示例", "reason": "quota_full", "note": "示例"}],
        }

    def write_json(self, path, document):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        return path

    def read_json(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def publish(self, *args):
        self.issues.mkdir(parents=True, exist_ok=True)
        path = self.write_json(self.root / "issue.json", self.issue)
        with redirect_stdout(io.StringIO()):
            add_issue.main([str(path), *args])

    def test_publish_and_rebuild_write_public_indexes_with_category_colors(self):
        self.publish()
        data = self.root / "data"
        issue = self.read_json(self.issues / f"{self.key}.json")
        self.assertNotIn("skipped", issue)
        self.assertFalse((data / "metrics").exists())
        day_path = data / "days" / f"{self.day}.json"
        for path in (data / "index.json", data / "latest.json", day_path):
            path.unlink()
        output = io.StringIO()
        with redirect_stdout(output):
            add_issue.main(["--rebuild"])
        self.assertIn("已重建：1 期", output.getvalue())
        index = self.read_json(data / "index.json")
        self.assertEqual(index["dates"][0]["date"], self.day)
        self.assertEqual(index["cats"], add_issue.CAT_STYLE)
        self.assertEqual(self.read_json(day_path)["issues"], [issue])
        latest = self.read_json(data / "latest.json")
        self.assertEqual(latest["lead"]["title"], issue["items"][0]["title"])
        self.assertEqual(set(latest["cats"]), add_issue.CATS)

    def test_inbox_view_reports_current_sources_and_candidates(self):
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        base = {"source": "lab", "sourceName": "实验室", "url": "https://example.org/a", "publishedAt": now,
                "tier": 1, "role": "primary", "layer": 1, "watch": ["Anthropic/Claude"], "flags": []}
        self.write_json(self.inbox / "items.json", {"generatedAt": now, "items": [
            {**base, "id": "news", "title": "xAI updates Grok"},
            {**base, "id": "cl", "title": "Changelog entry", "kind": "changelog"},
        ]})
        self.write_json(self.inbox / "source-status.json", {"sources": [
            {"id": "lab", "name": "实验室", "ok": True},
            {"id": "bad", "name": "示例失败来源", "ok": False},
        ]})
        args = ["inbox_view.py", "--dir", str(self.inbox)]
        out = io.StringIO()
        with patch.object(sys, "argv", args + ["--checked"]), redirect_stdout(out):
            self.assertEqual(inbox_view.main(), 0)
        self.assertEqual(json.loads(out.getvalue()), ["实验室"])
        out = io.StringIO()
        with patch.object(sys, "argv", args), redirect_stdout(out):
            self.assertEqual(inbox_view.main(), 0)
        self.assertIn("xAI updates Grok", out.getvalue())
        self.assertIn("功能更新候选", out.getvalue())


class ParserTests(unittest.TestCase):
    def test_claude_changelog_cards(self):
        html = ('<article data-post=""><div><span class="x__postDate text-caption">Dec 8, 2026</span>'
                '<h2 class="h"><a href="/changelog/claude-tag">Claude Tag is generally available</a></h2>'
                '<div><p class="b">Tag Claude in &#x27;Slack&#x27; channels.</p></div></div></article>')
        entries = fetch_inbox.parse_release_notes(html)
        self.assertEqual(len(entries), 1)
        e = entries[0]
        self.assertEqual(e["date"].isoformat(), "2026-12-08")
        self.assertEqual(e["title"], "Claude Tag is generally available")
        self.assertEqual(e["url"], "https://claude.com/changelog/claude-tag")
        self.assertEqual(e["snippet"], "Tag Claude in 'Slack' channels.")


if __name__ == "__main__":
    unittest.main()
