"""Check the release verifier's handling of skips and nested failures."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import verify_all


class TestVerification(unittest.TestCase):
    def run_suite(self, suite):
        with patch.object(unittest.TestLoader, "discover", return_value=suite), contextlib.redirect_stderr(io.StringIO()):
            return verify_all.run_unittest_dir(Path("."))

    def test_count_passes_directly(self):
        class Cases(unittest.TestCase):
            def test_ok(self):
                pass

            def test_skip(self):
                self.skipTest("platform")

            def test_subtests(self):
                for i in range(3):
                    with self.subTest(i=i):
                        self.fail()

        result, _ = self.run_suite(unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
        self.assertEqual((result.testsRun, result.passed, len(result.skipped)), (3, 1, 1))
        self.assertFalse(result.wasSuccessful())

    def test_empty_suite_is_not_success(self):
        result, _ = self.run_suite(unittest.TestSuite())
        self.assertFalse(result.wasSuccessful())

    def test_installed_audit_ignores_unrelated_packages(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_all, "ROOT", Path(tmp)):
            for package in ("core", "unrelated"):
                path = Path(tmp, package, "example.py")
                path.parent.mkdir()
                path.write_text("import socket\n", encoding="utf-8")
            hits = verify_all.audit_zero_network_imports()
            self.assertEqual(len(hits), 1)
            self.assertIn("core", hits[0])
