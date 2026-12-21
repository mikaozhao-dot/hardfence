"""Regression tests for the evidence recorder. No candidate code is invoked."""
import unittest

from evidence import record, compare, suite_digest


class EvidenceTests(unittest.TestCase):
    def sample(self):
        class Trial(unittest.TestCase):
            def test_ok(self):
                pass

            def test_skip(self):
                self.skipTest("unavailable")

            def test_subtests(self):
                for i in (1, 2):
                    with self.subTest(i=i):
                        self.fail()

            def test_error(self):
                raise ValueError("private details")

        return unittest.defaultTestLoader.loadTestsFromTestCase(Trial)

    def test_one_result_per_method_distinguishes_skip_and_error(self):
        report = record(self.sample())
        self.assertEqual(sorted(report.values()), ["error", "fail", "pass", "skip"])
        self.assertNotIn("private details", str(report))

    def test_invalid_denominators(self):
        with self.assertRaises(ValueError):
            record(unittest.TestSuite())
        with self.assertRaises(ValueError):
            record(unittest.TestSuite([self.sample(), self.sample()]))

    def test_fixture_error_cannot_look_like_a_pass(self):
        class Broken(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise OSError()

            def test_case(self):
                pass

        with self.assertRaises(ValueError):
            record(unittest.defaultTestLoader.loadTestsFromTestCase(Broken))

    def test_comparison_requires_same_test_code_and_ids(self):
        files = {"tests/test_a.py": "a" * 64}
        first = {"suite_sha256": suite_digest(files), "test_files": files,
                 "python": "3.12.0", "system": "Darwin", "cases": {"x": "pass"}}
        for change in [{"suite_sha256": "b" * 64}, {"cases": {"y": "pass"}},
                       {"test_files": {"tests/test_a.py": "b" * 64}},
                       {"system": "Windows"}, {"python": "3.11.0"},
                       {"cases": {"x": "unknown"}}, {"cases": {}}]:
            with self.assertRaises(ValueError):
                compare([first, first | change])
        self.assertEqual(compare([first, first | {"cases": {"x": "skip"}}]),
                         [{"pass": 1}, {"skip": 1}])

    def test_reject_copied_digest_even_if_both_manifests_are_wrong(self):
        bad = {"suite_sha256": "a" * 64, "test_files": {"test.py": "b" * 64},
               "cases": {"case": "pass"}, "python": "3.12.0", "system": "Darwin"}
        with self.assertRaises(ValueError):
            compare([bad, bad])
