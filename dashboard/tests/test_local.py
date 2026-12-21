import unittest, tempfile, os, io, contextlib, stat
from pathlib import Path
from dashboard.app import _say
from core.savings_ledger import archive_ledger,record_saving_event,iter_ledger_events
class LocalTest(unittest.TestCase):
    def test_no_session_fragment_in_output(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            _say("ready /#k=synthetic")
        self.assertNotIn("synthetic",out.getvalue())
    def test_append_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger"
            p.write_bytes(b"incomplete")
            p.chmod(stat.S_IWUSR)
            record_saving_event("mcp-diet","schema_fold",ledger_path=p)
            p.chmod(0o600)
            self.assertEqual(len(list(iter_ledger_events(ledger_path=p))),1)
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ledger"
            p.write_bytes(b"old")
            a=archive_ledger(p)
            p.write_bytes(b"new")
            b=archive_ledger(p)
            self.assertNotEqual(a,b)
            self.assertEqual((a.read_bytes(),b.read_bytes()),(b"old",b"new"))

    def test_desktop_languages(self):
        from dashboard.desktop import snapshot
        for lang, label in [("zh", "大文件拦截"), ("en", "Large files")]:
            vm = snapshot("sample", lang)
            self.assertTrue(vm["sample"])
            self.assertEqual(vm["engines"][0]["name"], label)
            self.assertEqual(len(vm["trend"]["days"]), 30)

    def test_desktop_notes_hidden(self):
        from dashboard.desktop import snapshot
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger"
            note = "secret-project/budget.csv /Users/demo/Private Client/src/main.py"
            record_saving_event("mcp-diet", "schema_fold", note=note, ledger_path=path)
            original = path.read_bytes()
            for lang in ("zh", "en"):
                self.assertNotIn("Private Client", str(snapshot("real", lang, path)))
                self.assertNotIn("secret-project", str(snapshot("real", lang, path)))
                self.assertEqual(snapshot("real-full", lang, path)["recent"][0]["detail"], note)
                snapshot("sample", lang, path)
            self.assertEqual(path.read_bytes(), original)
