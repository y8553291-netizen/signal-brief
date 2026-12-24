import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import search_index  # noqa: E402

SRC = [{"name": "OpenAI", "url": "https://openai.com/x"}]


class SearchIndexTest(unittest.TestCase):
    def setUp(self):
        self.day = {
            "date": "2026-12-20",
            "issues": [{"items": [{"cat": "model", "title": "标题", "body": "正文", "impact": "解读", "sources": SRC}],
                        "updates": [{"product": "Codex", "text": "新功能", "sources": SRC}]}],
            "specials": [{"slug": "devday", "cat": "product", "title": "专题", "summary": "概述", "sources": SRC,
                          "highlights": [{"title": "亮点", "body": "细节"}], "forYou": ["和你有关"]}],
            "models": [{"slug": "gpt-x", "name": "GPT-X", "org": "OpenAI", "rankText": "第 1", "sources": SRC,
                        "use": [{"where": "ChatGPT", "value": "Plus 起"}]}],
        }

    def test_every_kind_is_searchable(self):
        es = search_index.day_entries(self.day)
        self.assertEqual([e["k"] for e in es], ["model", "special", "item", "up"])
        self.assertEqual(es[0]["g"], "gpt-x")
        self.assertIn("亮点：细节", es[1]["b"])
        self.assertIn("和你有关", es[1]["b"])
        self.assertEqual(es[2]["i"], "解读")
        self.assertEqual((es[3]["c"], es[3]["p"], es[3]["t"]), ("up", "Codex", "新功能"))

    def test_one_file_per_month_newest_first(self):
        days = [dict(self.day, date=d) for d in ("2026-11-30", "2026-12-01", "2026-12-20")]
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(search_index.build(days, tmp), ["2026-11", "2026-12"])
            dec = json.loads((Path(tmp) / "2026-12.json").read_text(encoding="utf-8"))
        self.assertEqual([dec[0]["d"], dec[-1]["d"]], ["2026-12-20", "2026-12-01"])

    def test_real_data_is_complete(self):
        """仓库里每条新闻、功能更新、专题和模型卡都进搜索，一条不漏。"""
        want = got = 0
        for p in (ROOT / "data" / "days").glob("*.json"):
            day = json.loads(p.read_text(encoding="utf-8"))
            want += len(day["specials"]) + len(day["models"])
            want += sum(len(x["items"]) + len(x.get("updates", [])) for x in day["issues"])
            got += len(search_index.day_entries(day))
        self.assertGreater(want, 0)
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
