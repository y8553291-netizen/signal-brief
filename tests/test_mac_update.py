"""mac-widget/update.sh 的离线测试：用替身命令代替 curl、osascript、ps、open。"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIDGET = ROOT / "mac-widget" / "signal-widget.jsx"
SCRIPT = (ROOT / "mac-widget" / "update.sh").read_text(encoding="utf-8")
BASH = os.environ.get("TEST_BASH") or shutil.which("bash")
OLD = '// Signal 旧版\nconst POS_KEY = "signal-brief-pos-v2";\n'


@unittest.skipUnless(BASH, "没有 bash")
class MacUpdate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home dir"
        self.widgets = self.home / "Library/Application Support/Übersicht/widgets"
        self.widgets.mkdir(parents=True)
        self.bin = Path(tmp.name) / "bin"
        self.bin.mkdir()
        self.served = Path(tmp.name) / "served.jsx"
        self.served.write_bytes(WIDGET.read_bytes())
        self.stub("curl", f'while [ $# -gt 0 ]; do [ "$1" = -o ] && out="$2"; shift; done; cat "{self.served}" > "$out"')
        self.stub("osascript", "exit 1")
        self.stub("ps", "exit 0")
        self.stub("open", "exit 0")
        self.target = self.widgets / "signal-widget.jsx"
        self.target.write_text(OLD, encoding="utf-8")

    def stub(self, name, body):
        f = self.bin / name
        f.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        f.chmod(0o755)

    def run_script(self, script=SCRIPT):
        env = {**os.environ, "HOME": str(self.home), "PATH": f"{self.bin}:{os.environ['PATH']}"}
        r = subprocess.run([BASH], input=script.encode(), env=env, capture_output=True)
        return r.returncode, r.stdout.decode()

    def backups(self):
        return list((self.home / "Library/Application Support/Signal小组件备份").glob("*.jsx"))

    def test_replaces_and_backs_up_then_noop(self):
        other = self.widgets / "other.jsx"
        other.write_text("别的小组件", encoding="utf-8")
        code, out = self.run_script()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.target.read_bytes(), WIDGET.read_bytes())
        self.assertEqual([b.read_text(encoding="utf-8") for b in self.backups()], [OLD])
        self.assertEqual(other.read_text(encoding="utf-8"), "别的小组件")
        code, out = self.run_script()
        self.assertEqual(code, 0, out)
        self.assertIn("已经是最新版", out)
        self.assertEqual(len(self.backups()), 1)

    def test_bad_download_changes_nothing(self):
        whole = WIDGET.read_bytes()
        for body in (b"", whole[: len(whole) // 2], b"<html>404</html>"):
            self.served.write_bytes(body)
            code, out = self.run_script()
            self.assertEqual(code, 1, out)
            self.assertEqual(self.target.read_text(encoding="utf-8"), OLD)
        self.stub("curl", "exit 22")
        self.assertEqual(self.run_script()[0], 1)
        self.assertEqual(self.target.read_text(encoding="utf-8"), OLD)
        self.assertEqual(self.backups(), [])

    def test_truncated_script_does_nothing(self):
        for part in (0.3, 0.6, 0.9):
            self.run_script(SCRIPT[: int(len(SCRIPT) * part)])
            self.assertEqual(self.target.read_text(encoding="utf-8"), OLD)

    def test_needs_exactly_one_copy(self):
        copy = self.widgets / "signal-widget 2.jsx"
        copy.write_text(OLD, encoding="utf-8")
        code, out = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("找到 2 份", out)
        copy.unlink()
        self.target.unlink()
        code, out = self.run_script()
        self.assertEqual(code, 1)
        self.assertIn("找到 0 份", out)

    def test_custom_folder_from_settings_or_process(self):
        custom = self.home / "我的 小组件"
        custom.mkdir()
        self.target.unlink()
        for name, body in (
            ("osascript", f'echo "{custom}"'),
            ("ps", f'echo "/App/node server.js -d {custom} -p 41416 -s /x"'),
        ):
            target = custom / "sub.widget" / "index.jsx"
            target.parent.mkdir(exist_ok=True)
            target.write_text(OLD, encoding="utf-8")
            self.stub("osascript", "exit 1")
            self.stub(name, body)
            code, out = self.run_script()
            self.assertEqual(code, 0, out)
            self.assertEqual(target.read_bytes(), WIDGET.read_bytes())

    def test_widget_keeps_markers(self):
        text = WIDGET.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("// Signal"))
        self.assertTrue(text.rstrip("\n").splitlines()[-1].startswith("// signal-widget:end"))
        self.assertIn("signal-brief-pos-v", text)
        self.assertIn('className="dan"', text)


if __name__ == "__main__":
    unittest.main()
