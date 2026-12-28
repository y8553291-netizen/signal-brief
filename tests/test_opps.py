import contextlib
import io
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import opps  # noqa: E402

SRC = [{"name": "官网", "url": "https://example.org/visa"}]
VISA = {"slug": "test-visa", "title": "测试签证", "who": "18–30 岁", "step": "先登记", "sources": SRC}


class OppsTests(unittest.TestCase):
    def reasons(self, o, day, since):
        return [why for _, why in opps.due([o], date.fromisoformat(day), date.fromisoformat(since))]

    def test_reminds_on_opening_and_before_closing_once(self):
        o = {**VISA, "opens": "2027-05-01", "closes": "2027-05-31"}
        self.assertEqual(self.reasons(o, "2027-05-01", "2027-04-30"), ["开放申请"])
        self.assertEqual(self.reasons(o, "2027-05-02", "2027-05-01"), [])
        self.assertEqual(self.reasons(o, "2027-05-17", "2027-05-16"), ["快截止"])
        self.assertEqual(self.reasons(o, "2027-05-28", "2027-05-27"), ["快截止"])

    def test_missed_day_is_caught_up_and_closed_is_silent(self):
        o = {**VISA, "opens": "2027-05-01", "closes": "2027-05-31"}
        self.assertEqual(self.reasons(o, "2027-05-30", "2027-05-26"), ["快截止"])
        self.assertEqual(self.reasons(o, "2027-06-02", "2027-05-20"), [])

    def test_unknown_dates_use_check(self):
        self.assertEqual(self.reasons({**VISA, "check": "2027-05-01"}, "2027-05-01", "2027-04-30"), ["去官网查开放日期"])

    def test_rejects_incomplete_or_wrong_dates(self):
        for o in (VISA, {**VISA, "opens": "2027-13-01"}, {**VISA, "opens": "2027-06-01", "closes": "2027-05-01"},
                  {**VISA, "check": "2027-05-01", "sources": []}, {**VISA, "check": "2027-05-01", "who": ""}):
            with self.subTest(o=o), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                opps.normalize(o)

    def test_saved_list_is_valid(self):
        for o in opps.load():
            self.assertEqual(opps.normalize(o), o)


if __name__ == "__main__":
    unittest.main()
