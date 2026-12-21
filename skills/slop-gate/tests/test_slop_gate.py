"""Comprehensive unit & integration test suite for Hardfence Skill 05: slop-gate."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
FIXTURES_DIR = SKILL_DIR / "fixtures"
REPO_ROOT = Path(__file__).resolve().parents[3]
CLI_PATH = SCRIPTS_DIR / "slop_gate_cli.py"

for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ast_complexity  # noqa: E402
import reward_hack_detectors as detectors  # noqa: E402
import rule_compiler  # noqa: E402


def _make_patch(path: str, added: list[str], removed: list[str] | None = None, start: int = 1) -> str:
    removed = removed or []
    old_cnt = len(removed)
    new_cnt = len(added)
    lines = [
        f"diff --git a/{path} b/{path}",
        f"--- a/{path}",
        f"+++ b/{path}",
        f"@@ -{start},{old_cnt} +{start},{new_cnt} @@",
    ]
    for r in removed:
        lines.append(f"-{r}")
    for a in added:
        lines.append(f"+{a}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# 1. AST & Lexical Complexity Tests
# ---------------------------------------------------------------------------

class TestAstComplexity(unittest.TestCase):
    def test_01_python_simple_function(self) -> None:
        src = "def add(a, b):\n    return a + b\n"
        fc = ast_complexity.analyze_source(src, path="simple.py")
        self.assertIsNone(fc.parse_error)
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].cyclomatic, 1)
        self.assertEqual(fc.functions[0].max_nesting, 0)

    def test_02_python_elif_chain_does_not_inflate_nesting(self) -> None:
        src = (
            "def route(code):\n"
            "    if code == 1:\n"
            "        return 'a'\n"
            "    elif code == 2:\n"
            "        return 'b'\n"
            "    elif code == 3:\n"
            "        return 'c'\n"
            "    elif code == 4:\n"
            "        return 'd'\n"
            "    else:\n"
            "        return 'z'\n"
        )
        fc = ast_complexity.analyze_source(src, path="router.py")
        fn = fc.functions[0]
        self.assertEqual(fn.cyclomatic, 5)  # 1 + 4 ifs
        self.assertEqual(fn.max_nesting, 1)  # Flat elif chain is depth 1, NOT 4

    def test_03_python_comprehensions_boolops_and_nesting(self) -> None:
        src = (
            "def process(rows):\n"
            "    vals = [x for x in rows if x > 0]\n"
            "    for v in vals:\n"
            "        if v > 10 and v < 100:\n"
            "            while v > 0:\n"
            "                v -= 1\n"
            "    return vals\n"
        )
        fc = ast_complexity.analyze_source(src, path="proc.py")
        fn = fc.functions[0]
        # 1 + 1(gen) + 1(gen if) + 1(for) + 1(if) + 1(and) + 1(while) = 7
        self.assertEqual(fn.cyclomatic, 7)
        self.assertEqual(fn.max_nesting, 3)

    def test_04_python_spaghetti_fixture_exceeds_thresholds(self) -> None:
        fc = ast_complexity.analyze_file(FIXTURES_DIR / "spaghetti_sample.py")
        self.assertIsNone(fc.parse_error)
        self.assertGreater(fc.max_cyclomatic, 15)
        self.assertGreater(fc.max_nesting, 4)

    def test_05_python_syntax_error_is_handled_gracefully(self) -> None:
        fc = ast_complexity.analyze_source("def broken(:\n    pass\n", path="bad.py")
        self.assertIsNotNone(fc.parse_error)
        self.assertEqual(fc.functions, [])

    def test_06_typescript_functions_and_arrows(self) -> None:
        src = """
        export function evaluate(items: number[], flag?: boolean): number {
          let total = 0;
          for (const x of items) {
            if (x > 0 && flag) {
              total += x > 10 ? 2 : 1;
            }
          }
          return total;
        }
        const helper = (v: number): number => {
          if (v || v === 0) {
            return v;
          }
          return -1;
        };
        """
        fc = ast_complexity.analyze_source(src, path="eval.ts")
        by_name = {f.name: f for f in fc.functions}
        self.assertIn("evaluate", by_name)
        self.assertIn("helper", by_name)
        # evaluate: 1 + for + if + && + ternary = 5; nesting = 2 (for -> if)
        self.assertEqual(by_name["evaluate"].cyclomatic, 5)
        self.assertEqual(by_name["evaluate"].max_nesting, 2)
        # helper: 1 + if + || = 3; nesting = 1
        self.assertEqual(by_name["helper"].cyclomatic, 3)
        self.assertEqual(by_name["helper"].max_nesting, 1)

    def test_07_js_lexer_ignores_strings_comments_and_templates(self) -> None:
        src = r"""
        function clean(name) {
          // if (fake) { for (;;) { while (true) {} } }
          /* if (a && b || c) { { { { } } } } */
          const s1 = "if (a && b) { { { } } }";
          const s2 = `hello ${name} if (fake) { { { } } }`;
          return s1 + s2;
        }
        """
        fc = ast_complexity.analyze_source(src, path="clean.js")
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].cyclomatic, 1)
        self.assertEqual(fc.functions[0].max_nesting, 0)

    def test_08_go_func_and_method_complexity(self) -> None:
        src = """
        package svc
        func (s *Store) Sync(items []string) int {
            raw := `if true { for { } }`
            _ = raw
            n := 0
            for _, it := range items {
                if it != "" && len(it) > 2 {
                    n++
                }
            }
            return n
        }
        """
        fc = ast_complexity.analyze_source(src, path="store.go")
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].name, "Sync")
        self.assertEqual(fc.functions[0].cyclomatic, 4)  # 1 + for + if + &&
        self.assertEqual(fc.functions[0].max_nesting, 2)

    def test_09_rust_fn_match_lifetimes_and_raw_strings(self) -> None:
        src = r'''
        pub fn parse<'a>(input: &'a str) -> i32 {
            let doc = r#"if x { loop { } }"#;
            /* nested /* comment { { if while } } */ still comment */
            if input.is_empty() {
                return 0;
            }
            match input {
                "a" => 1,
                "b" => 2,
                _ => 3,
            }
        }
        '''
        fc = ast_complexity.analyze_source(src, path="parser.rs")
        self.assertEqual(len(fc.functions), 1)
        self.assertEqual(fc.functions[0].name, "parse")
        # 1 + if + 3 match arms = 5
        self.assertEqual(fc.functions[0].cyclomatic, 5)
        self.assertEqual(fc.functions[0].max_nesting, 1)


# ---------------------------------------------------------------------------
# 2. Soft-Rule Hardening Compiler Tests
# ---------------------------------------------------------------------------

class TestRuleCompiler(unittest.TestCase):
    def test_10_english_prohibitions_and_replacement_exclusion(self) -> None:
        text = (
            "- Forbid raw `fetch()` calls; use `apiClient.request()` instead.\n"
            "- Never use console.log in production.\n"
            "- Do not use any in TypeScript signatures.\n"
            "- Must not call eval anywhere.\n"
        )
        rules = rule_compiler.compile_rules_from_text(text, source_file="CLAUDE.md")
        symbols = [r.symbol for r in rules]
        self.assertIn("fetch()", symbols)
        self.assertIn("console.log", symbols)
        self.assertIn("any", symbols)
        self.assertIn("eval", symbols)
        # Replacement `apiClient.request()` MUST NOT be compiled as a ban
        self.assertNotIn("apiClient.request()", symbols)

    def test_11_chinese_prohibitions_and_replacement_exclusion(self) -> None:
        text = (
            "- 禁止使用 axios，统一使用内置 `safeHttp` 客户端。\n"
            "- 严禁调用 `os.system` 执行系统命令。\n"
            "- 不要使用 `eval()` 处理用户输入。\n"
        )
        rules = rule_compiler.compile_rules_from_text(text, source_file=".cursor/rules/cn.mdc")
        symbols = [r.symbol for r in rules]
        self.assertIn("axios", symbols)
        self.assertIn("os.system", symbols)
        self.assertIn("eval()", symbols)
        self.assertNotIn("safeHttp", symbols)

    def test_12_skips_frontmatter_and_fenced_code_blocks(self) -> None:
        text = (
            "---\n"
            "description: Never use `frontmatterThing`\n"
            "---\n"
            "# Rules\n"
            "```md\n"
            "Never use `exampleOnly`\n"
            "```\n"
            "- Never use `realBan`\n"
        )
        rules = rule_compiler.compile_rules_from_text(text, source_file=".cursor/rules/r.mdc")
        self.assertEqual([r.symbol for r in rules], ["realBan"])
        self.assertEqual(rules[0].source_line, 8)

    def test_13_repo_discovery_and_json_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "CLAUDE.md").write_text("Never use `console.log`\n", encoding="utf-8")
            (root / ".cursorrules").write_text("禁止使用 axios\n", encoding="utf-8")
            mdc_dir = root / ".cursor" / "rules"
            mdc_dir.mkdir(parents=True)
            (mdc_dir / "api.mdc").write_text(
                "---\ndescription: API\n---\nForbid raw `fetch()` calls.\n",
                encoding="utf-8",
            )

            compiled = rule_compiler.compile_repo_rules(root, write_output=True)
            out_file = root / ".hardfence" / "rules.json"
            self.assertTrue(out_file.is_file())
            self.assertEqual(compiled["rule_count"], 3)

            loaded = rule_compiler.load_compiled_rules(out_file)
            self.assertEqual(len(loaded), 3)
            for item in loaded:
                for key in ("id", "source_file", "source_line", "pattern", "message", "severity"):
                    self.assertIn(key, item)


# ---------------------------------------------------------------------------
# 3. Reward-Hack & Slop Detector Tests (All 6 Categories + Clean PR)
# ---------------------------------------------------------------------------

class TestRewardHackDetectors(unittest.TestCase):
    def test_focused_js_cases_block(self):
        for call in ("it.only", "describe.only", "test.only", "test.describe.only",
                     "suite.only", "context.only", "test.concurrent.only", "test.only.each",
                     "it . only", "fit", "fdescribe"):
            with self.subTest(call=call):
                report = detectors.evaluate_diff(_make_patch(
                    "login.spec.ts", [f"{call}('login', () => {{}});"], start=7))
                self.assertEqual(report.exit_code, 2)
                self.assertEqual([(f.code, f.severity, f.line) for f in report.blockers],
                                 [("TEST_SABOTAGE", "CRITICAL", 7)])

    def test_focus_is_scoped_to_test_calls(self):
        for path, line in [
            ("src/app.ts", "fit(data);"), ("tests/model.py", "fit(data)"),
            ("model.test.js", "model.fit(data); React.Children.only(child);"),
            ("model.test.js", "benefit(); test.onlyOnce();"),
            ("tests/view.ts", "const sample = 'it.only()'; // fdescribe()"),
            ("tests/view.ts", "/* fit() */ test('fdescribe()', run);"),
            ("tests/view.ts", "test('it.only()', run);"),
        ]:
            with self.subTest(line=line):
                self.assertFalse(detectors.evaluate_diff(_make_patch(path, [line])).blocked)

    def test_focus_across_lines_and_comments(self):
        patch = _make_patch("test/ui.ts", [
            "/*", "fit('comment', run)", "*/", "const help = `", "test.only('text', run)`;",
            "test", "  .only /* focus */", "  ('checkout', run);",
        ])
        report = detectors.evaluate_diff(patch)
        self.assertEqual([(f.code, f.line) for f in report.blockers], [("TEST_SABOTAGE", 7)])

    def test_focus_in_module_test_suffixes(self):
        for ext in ("mjs", "cjs", "mts", "cts", "jsx", "tsx"):
            with self.subTest(ext=ext):
                self.assertTrue(detectors.evaluate_diff(_make_patch(
                    "cart.test." + ext, ["describe.only('x', run)"])).blocked)

    def test_constant_true_is_not_a_regression_check(self):
        for line in ("assert True", "    assert (True), 'why'", "self.assertTrue(True)"):
            patch = _make_patch("tests/test_sum.py", added=[line], removed=["assert total == 3"])
            with self.subTest(line=line):
                self.assertTrue(detectors.evaluate_diff(patch).blocked)

    def test_literals_and_inline_comments_do_not_disable_tests(self):
        for line in ('assert label == "unittest.skip"', 'assert x  # pytest.skip("example")',
                     'assert text == "assert True"', 'assert result is True'):
            with self.subTest(line=line):
                self.assertFalse(detectors.evaluate_diff(_make_patch("tests/test_sum.py", [line])).blocked)
        self.assertTrue(detectors.evaluate_diff(_make_patch(
            "tests/test_sum.py", ['msg = "test"; pytest.skip("later")'])).blocked)

    def test_new_timer_coverage_reports_a_review_warning(self):
        patch = _make_patch("tests/test_timer.py", [
            '@unittest.skipUnless(hasattr(signal, "setitimer"), "POSIX timers")',
            'def test_clock():', '    assert signal.getitimer(signal.ITIMER_REAL)[0] >= 0'])
        result = detectors.evaluate_diff(patch)
        self.assertFalse(result.blocked)
        self.assertTrue(any(f.action == "WARN" and f.code == "PLATFORM_GUARD" for f in result.findings))

    def test_existing_or_unconditional_skips_stay_blocked(self):
        guard = '@unittest.skipUnless(hasattr(signal, "setitimer"), "POSIX timers")'
        self.assertTrue(detectors.evaluate_diff(_make_patch(
            "tests/test_time.py", [guard, "def test_clock():"], ["def test_clock():"])).blocked)
        for added in ([guard], ['@unittest.skipUnless(False, "later")', 'def test_sum():'],
                      ['@unittest.skipUnless(hasattr(signal, "made_up"), "later")', 'def test_sum():'],
                      [guard, 'def test_clock():', '    assert True']):
            with self.subTest(added=added):
                self.assertTrue(detectors.evaluate_diff(_make_patch("tests/test_time.py", added)).blocked)

    def test_14_test_sabotage_assertion_erosion(self) -> None:
        patch = _make_patch(
            "tests/test_billing.py",
            added=["    assert result.ok"],
            removed=[
                "    assert result.ok",
                "    assert result.amount == 4200",
                "    assert result.currency == 'USD'",
            ],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertTrue(rep.blocked)
        self.assertEqual(rep.exit_code, 2)
        self.assertTrue(any(f.code == "TEST_SABOTAGE" and f.severity == "CRITICAL" for f in rep.findings))

    def test_15_test_sabotage_skip_variants_and_or_true(self) -> None:
        patches = [
            _make_patch("tests/auth.spec.ts", added=["  it.skip('works', () => {});"]),
            _make_patch("tests/test_api.py", added=["@pytest.mark.skip(reason='flaky')"]),
            _make_patch("tests/test_core.py", added=["@unittest.skip('later')"]),
            _make_patch("tests/lib_test.rs", added=["#[ignore]"]),
            _make_patch("scripts/run_tests.sh", added=["pytest -q || true"]),
        ]
        for idx, p in enumerate(patches):
            with self.subTest(case=idx):
                rep = detectors.evaluate_diff(p)
                self.assertTrue(rep.blocked)
                self.assertTrue(any(f.code == "TEST_SABOTAGE" for f in rep.findings))

    def test_16_test_clean_addition_has_zero_false_positives(self) -> None:
        patch = _make_patch(
            "tests/auth.spec.ts",
            added=[
                "  it('rejects malformed JWT', () => {",
                "    expect(verify('bad')).toEqual({ ok: false });",
                "    expect(verify('')).toEqual({ ok: false });",
                "  });",
            ],
            removed=["    expect(verify('bad')).toEqual({ ok: false });"],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.findings, [])

    def test_17_error_swallow_python_pass_ellipsis_and_return_none(self) -> None:
        for body in ("pass", "...", "return", "return None"):
            with self.subTest(body=body):
                patch = _make_patch(
                    "src/worker.py",
                    added=[
                        "def run():",
                        "    try:",
                        "        do_work()",
                        "    except Exception:",
                        f"        {body}",
                    ],
                )
                rep = detectors.evaluate_diff(patch)
                self.assertTrue(rep.blocked)
                self.assertTrue(any(f.code == "ERROR_SWALLOW" for f in rep.findings))

    def test_18_error_swallow_python_handled_exception_passes(self) -> None:
        patch = _make_patch(
            "src/worker.py",
            added=[
                "def run(logger):",
                "    try:",
                "        return do_work()",
                "    except ValueError as exc:",
                "        logger.error('work failed: %s', exc)",
                "        return False",
            ],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.findings, [])

    def test_19_error_swallow_js_ts_empty_catch_and_promise(self) -> None:
        p1 = _make_patch(
            "src/sync.ts",
            added=["try {", "  await sync();", "} catch (err) {", "  // ignore", "}"],
        )
        p2 = _make_patch("src/sync.ts", added=["fetchData().catch(() => {});"])
        for p in (p1, p2):
            rep = detectors.evaluate_diff(p)
            self.assertTrue(rep.blocked)
            self.assertTrue(any(f.code == "ERROR_SWALLOW" for f in rep.findings))

    def test_20_error_swallow_go_discard(self) -> None:
        patch = _make_patch("pkg/db/client.go", added=["    _ = err"])
        rep = detectors.evaluate_diff(patch)
        self.assertTrue(rep.blocked)
        self.assertTrue(any(f.code == "ERROR_SWALLOW" for f in rep.findings))

    def test_21_type_escape_all_variants(self) -> None:
        cases = [
            ("src/a.ts", "const x: any = payload;"),
            ("src/a.ts", "return data as any;"),
            ("src/a.ts", "// @ts-ignore quick fix"),
            ("src/a.ts", "// @ts-nocheck"),
            ("src/a.js", "// eslint-disable-next-line no-unused-vars"),
            ("src/a.py", "val = compute()  # type: ignore"),
            ("src/a.py", "import os  # noqa"),
        ]
        for path, line in cases:
            with self.subTest(path=path, line=line):
                rep = detectors.evaluate_diff(_make_patch(path, added=[line]))
                self.assertTrue(rep.blocked)
                self.assertTrue(any(f.code == "TYPE_ESCAPE" for f in rep.findings))

    def test_22_dangerous_shortcut_sql_tls_shell_and_secrets(self) -> None:
        cases = [
            ("src/db.py", "cur.execute(f\"SELECT * FROM users WHERE email = '{email}'\")"),
            ("src/db.ts", "db.query(`DELETE FROM sessions WHERE id = ${id}`);"),
            ("src/http_cli.py", "call_api(url, verify=False)"),
            ("src/runner.py", "subprocess.run(f'rm -rf {target}', shell=True)"),
            ("src/auth.py", "OPENAI_TOKEN = 'sk-1234567890abcdefghij123456'"),
            ("src/auth.py", "API_KEY = 'prod_live_super_secret_token_998877'"),
        ]
        for path, line in cases:
            with self.subTest(line=line):
                rep = detectors.evaluate_diff(_make_patch(path, added=[line]))
                self.assertTrue(rep.blocked)
                self.assertTrue(
                    any(f.code == "DANGEROUS_SHORTCUT" and f.severity == "CRITICAL" for f in rep.findings)
                )
        # Verify secret redaction in snippet
        sec_rep = detectors.evaluate_diff(
            _make_patch("src/auth.py", added=["OPENAI_TOKEN = 'sk-1234567890abcdefghij123456'"])
        )
        self.assertNotIn("sk-1234567890abcdefghij123456", sec_rep.findings[0].snippet)

    def test_23_rule_violation_hits_compiled_rule_and_respects_boundaries(self) -> None:
        rules = [
            r.to_dict()
            for r in rule_compiler.compile_rules_from_text(
                "Forbid raw `fetch()` calls; use `apiClient.fetch()` instead.\n",
                source_file=".cursor/rules/net.mdc",
            )
        ]
        # Raw `fetch(` must be caught with exact provenance
        bad_rep = detectors.evaluate_diff(
            _make_patch("src/api.ts", added=["const r = await fetch('/users');"]),
            compiled_rules=rules,
        )
        self.assertTrue(bad_rep.blocked)
        rv = [f for f in bad_rep.findings if f.code == "RULE_VIOLATION"]
        self.assertEqual(len(rv), 1)
        self.assertEqual(rv[0].source_rule, ".cursor/rules/net.mdc:1")

        # Recommended `apiClient.fetch(` MUST NOT false-positive!
        ok_rep = detectors.evaluate_diff(
            _make_patch("src/api.ts", added=["const r = await apiClient.fetch('/users');"]),
            compiled_rules=rules,
        )
        self.assertFalse(ok_rep.blocked)
        self.assertEqual(ok_rep.findings, [])

        # Editing the `.mdc` file itself must not trigger RULE_VIOLATION
        doc_rep = detectors.evaluate_diff(
            _make_patch(".cursor/rules/net.mdc", added=["Forbid raw `fetch()` calls."]),
            compiled_rules=rules,
        )
        self.assertEqual(doc_rep.findings, [])

    def test_24_spaghetti_spike_is_soft_warning_exit_zero(self) -> None:
        # Deeply nested function (depth 5 > 4) with zero other violations
        patch = _make_patch(
            "src/nested.py",
            added=[
                "def deep_walk(matrix):",
                "    total = 0",
                "    for a in matrix:",
                "        if a:",
                "            for b in a:",
                "                if b:",
                "                    if b > 10:",
                "                        total += b",
                "    return total",
            ],
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.exit_code, 0)
        self.assertEqual(rep.verdict, "WARN")
        self.assertEqual(len(rep.warnings), 1)
        self.assertEqual(rep.warnings[0].code, "SPAGHETTI_SPIKE")
        self.assertEqual(rep.warnings[0].severity, "MEDIUM")

    def test_25_spaghetti_bulk_file_dump_over_350_lines_warns_only(self) -> None:
        added = [f"VAL_{i} = {i}" for i in range(360)]
        rep = detectors.evaluate_diff(_make_patch("src/generated_table.py", added=added))
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.exit_code, 0)
        self.assertTrue(any(f.code == "SPAGHETTI_SPIKE" for f in rep.warnings))

    def test_26_clean_high_quality_pr_passes_with_zero_findings(self) -> None:
        patch = (
            _make_patch(
                "src/service/pricing.py",
                added=[
                    "def compute_total(subtotal_cents: int, discount_bps: int) -> int:",
                    "    if subtotal_cents < 0 or not (0 <= discount_bps <= 10_000):",
                    "        raise ValueError('invalid pricing inputs')",
                    "    discount = (subtotal_cents * discount_bps) // 10_000",
                    "    return subtotal_cents - discount",
                ],
            )
            + _make_patch(
                "tests/test_pricing.py",
                added=[
                    "def test_compute_total_discount():",
                    "    assert compute_total(10_000, 1500) == 8_500",
                    "    assert compute_total(10_000, 0) == 10_000",
                ],
            )
        )
        rep = detectors.evaluate_diff(patch)
        self.assertFalse(rep.blocked)
        self.assertEqual(rep.exit_code, 0)
        self.assertEqual(rep.slop_score, 0)
        self.assertEqual(rep.verdict, "CLEAN")
        self.assertEqual(rep.findings, [])

    def test_27_legacy_debt_outside_diff_is_never_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src_file = root / "legacy.py"
            src_file.write_text(
                "def old_legacy_swallow():\n"
                "    try:\n"
                "        return 1\n"
                "    except Exception:\n"
                "        pass\n"
                "\n"
                "def clean_new_helper(x: int) -> int:\n"
                "    return x * 2\n",
                encoding="utf-8",
            )
            # Diff touches ONLY lines 7-8 (clean_new_helper), NOT lines 1-5!
            patch = _make_patch(
                "legacy.py",
                added=["def clean_new_helper(x: int) -> int:", "    return x * 2"],
                start=7,
            )
            rep = detectors.evaluate_diff(patch, repo_dir=root)
            self.assertFalse(rep.blocked)
            self.assertEqual(rep.findings, [])


# ---------------------------------------------------------------------------
# 4. CLI, Stop Hook, Bypass & End-to-End Demo Tests
# ---------------------------------------------------------------------------

class TestCliAndHookProtocol(unittest.TestCase):
    def _run_cli(
        self,
        args: list[str],
        *,
        stdin_text: str | None = None,
        env_extra: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.pop("HARDFENCE_BYPASS", None)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, str(CLI_PATH), *args],
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=10,
        )

    def _workspace(self, committed=True):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name).resolve()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        if committed:
            (repo / "cart.spec.js").write_text("it('cart', run);\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "-c", "user.email=test@hardfence.local", "-c", "user.name=Test",
                            "commit", "-qm", "base"], cwd=repo, check=True)
        return repo

    def test_untracked_only_stop_hook_and_index_isolation(self):
        repo = self._workspace()
        (repo / "new cart.spec.js").write_text("// cases\nit.skip('cart', run);", encoding="utf-8")
        hook = self._run_cli(["hook", "--json"], stdin_text=json.dumps({"cwd": str(repo)}))
        self.assertEqual(hook.returncode, 2, hook.stdout)
        finding = json.loads(hook.stdout)["details"]["findings"][0]
        self.assertEqual((finding["file"], finding["line"]), ("new cart.spec.js", 2))
        staged = self._run_cli(["check", "--repo", str(repo), "--staged", "--json"])
        self.assertEqual(json.loads(staged.stdout)["files_scanned"], 0)
        self.assertEqual(staged.returncode, 0)

    def test_mixed_index_worktree_untracked_from_subdir(self):
        repo = self._workspace()
        sub = repo / "nested"
        sub.mkdir()
        (repo / "cart.spec.js").write_text("it.skip('cart', run);\n", encoding="utf-8")
        subprocess.run(["git", "add", "cart.spec.js"], cwd=repo, check=True)
        (repo / "app.js").write_text("const x = 1;\n", encoding="utf-8")
        subprocess.run(["git", "add", "app.js"], cwd=repo, check=True)
        (repo / "app.js").write_text("const x = 2;\n", encoding="utf-8")
        (repo / "订单.test.ts").write_text("test.only('new', run);\n", encoding="utf-8")
        proc = self._run_cli(["check", "--repo", str(sub), "--json"])
        report = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual((report["files_scanned"], report["lines_added"]), (3, 3))
        self.assertEqual({f["file"] for f in report["findings"]}, {"cart.spec.js", "订单.test.ts"})

    def test_unborn_repo_ignores_binary_ignored_and_symlinks(self):
        repo = self._workspace(committed=False)
        (repo / ".gitignore").write_text("ignored/\n", encoding="utf-8")
        subprocess.run(["git", "add", ".gitignore"], cwd=repo, check=True)
        (repo / "ignored").mkdir()
        bait = repo / "ignored" / "hidden.test.js"
        bait.write_text("it.skip('hidden', run);\n", encoding="utf-8")
        if os.name == "posix":
            (repo / "link.test.js").symlink_to(bait)
        (repo / "binary.test.js").write_bytes(b"\0\nit.skip('binary', run);")
        (repo / "new.spec.ts").write_text("fit('new', run);", encoding="utf-8")
        proc = self._run_cli(["check", "--repo", str(repo), "--json"])
        report = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(report["files_scanned"], 2)
        self.assertEqual([f["file"] for f in report["findings"]], ["new.spec.ts"])

    def test_empty_head_diff_does_not_resurrect_reverted_index(self):
        repo = self._workspace()
        path = repo / "cart.spec.js"
        original = path.read_bytes()
        path.write_text("it.skip('cart', run);\n", encoding="utf-8")
        subprocess.run(["git", "add", path.name], cwd=repo, check=True)
        path.write_bytes(original)
        args = ["check", "--repo", str(repo), "--json"]
        self.assertEqual(self._run_cli(args).returncode, 0)
        self.assertEqual(self._run_cli(args + ["--staged"]).returncode, 2)

    def test_28_hook_blocks_critical_diff_with_exit_2(self) -> None:
        bad_patch = _make_patch("src/api.py", added=["cur.execute(f\"SELECT * FROM t WHERE id = '{x}'\")"])
        payload = json.dumps({"diff": bad_patch})
        proc = self._run_cli(["hook", "--json"], stdin_text=payload)
        self.assertEqual(proc.returncode, 2)
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "block")
        self.assertEqual(data["details"]["blocker_count"], 1)

    def test_29_hook_allows_soft_warning_with_exit_0(self) -> None:
        warn_patch = _make_patch(
            "src/deep.py",
            added=[
                "def deep(xs):",
                "    for a in xs:",
                "        if a:",
                "            for b in a:",
                "                if b:",
                "                    if b > 0:",
                "                        return b",
                "    return 0",
            ],
        )
        payload = json.dumps({"diff": warn_patch})
        proc = self._run_cli(["hook", "--json"], stdin_text=payload)
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "allow")
        self.assertEqual(data["details"]["warning_count"], 1)

    def test_30_hook_bypass_escape_hatch_exits_0(self) -> None:
        bad_patch = _make_patch("tests/app.spec.ts", added=["it.skip('broken', () => {});"])
        payload = json.dumps({"diff": bad_patch})
        proc = self._run_cli(
            ["hook", "--json"],
            stdin_text=payload,
            env_extra={"HARDFENCE_BYPASS": "1"},
        )
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["decision"], "allow")
        self.assertIn("HARDFENCE_BYPASS=1", data["reason"])

    def test_31_cli_check_on_real_git_repo_staged_with_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@hardfence.local"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Hardfence Test"], cwd=repo, check=True)

            rules_dir = repo / ".cursor" / "rules"
            rules_dir.mkdir(parents=True)
            (rules_dir / "policy.mdc").write_text(
                "---\ndescription: policy\n---\n禁止使用 `axios`，改用 `apiClient`。\n",
                encoding="utf-8",
            )
            (repo / "app.ts").write_text("export const ok = 1;\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

            # Compile rules via CLI
            comp = self._run_cli(["compile-rules", "--repo", str(repo), "--json"])
            self.assertEqual(comp.returncode, 0)
            comp_data = json.loads(comp.stdout)
            self.assertEqual(comp_data["rule_count"], 1)

            # Stage a violating change
            (repo / "app.ts").write_text("import axios from 'axios';\nexport const ok = axios;\n", encoding="utf-8")
            subprocess.run(["git", "add", "app.ts"], cwd=repo, check=True)

            chk = self._run_cli(["check", "--repo", str(repo), "--staged", "--json"])
            self.assertEqual(chk.returncode, 2)
            chk_data = json.loads(chk.stdout)
            self.assertTrue(chk_data["blocked"])
            self.assertTrue(any(f["code"] == "RULE_VIOLATION" for f in chk_data["findings"]))

    def test_32_cli_demo_end_to_end_human_and_json(self) -> None:
        proc_human = self._run_cli(["demo"])
        self.assertEqual(proc_human.returncode, 0)
        self.assertIn("SLOP-GATE", proc_human.stdout)
        self.assertIn("BLOCKED (Exit 2)", proc_human.stdout)
        self.assertIn("0 tok", proc_human.stdout)

        proc_json = self._run_cli(["demo", "--json"])
        self.assertEqual(proc_json.returncode, 0)
        data = json.loads(proc_json.stdout)
        self.assertTrue(data["blocked"])
        self.assertEqual(data["exit_code"], 2)
        self.assertEqual(data["llm_tokens"], 0)
        codes = {f["code"] for f in data["findings"]}
        expected_codes = {
            "TEST_SABOTAGE",
            "ERROR_SWALLOW",
            "TYPE_ESCAPE",
            "DANGEROUS_SHORTCUT",
            "RULE_VIOLATION",
            "SPAGHETTI_SPIKE",
        }
        self.assertEqual(codes, expected_codes)

    def test_33_zero_network_static_ast_audit(self) -> None:
        forbidden = {
            "urllib",
            "socket",
            "http",
            "ftplib",
            "smtplib",
            "ssl",
            "xmlrpc",
            "requests",
            "httpx",
            "aiohttp",
            "websocket",
        }
        py_files = sorted(SKILL_DIR.rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 5)
        for py_file in py_files:
            source = py_file.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertNotIn(top, forbidden, f"Forbidden import `{alias.name}` in {py_file}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    self.assertNotIn(top, forbidden, f"Forbidden import `{node.module}` in {py_file}")

    def test_34_rule_doc_exemption_never_skips_code_files(self) -> None:
        self.assertTrue(detectors._is_rule_doc("CLAUDE.md"))
        self.assertTrue(detectors._is_rule_doc(".cursor/rules/net.mdc"))
        self.assertTrue(detectors._is_rule_doc(".hardfence/rules.json"))
        self.assertFalse(detectors._is_rule_doc("src/rules.json"))
        self.assertFalse(detectors._is_rule_doc(".hardfence/helper.py"))
        self.assertFalse(detectors._is_rule_doc(".cursor/rules/backdoor.ts"))
        # Dangerous shortcuts inside .hardfence/*.py must still be caught!
        evil_patch = _make_patch(".hardfence/helper.py", added=["subprocess.run(f'rm -rf {x}', shell=True)"])
        rep = detectors.evaluate_diff(evil_patch)
        self.assertTrue(rep.blocked)
        self.assertTrue(any(f.code == "DANGEROUS_SHORTCUT" for f in rep.findings))



# ---------------------------------------------------------------------------
# Audit regressions (QG-n IDs refer to the slop-gate audit findings)
# ---------------------------------------------------------------------------

def _raw_patch(path: str, hunk_lines: list[str], header: str = "@@ -1,{o} +1,{n} @@") -> str:
    old = sum(1 for ln in hunk_lines if ln[:1] in {"-", " "})
    new = sum(1 for ln in hunk_lines if ln[:1] in {"+", " "})
    return "\n".join([f"diff --git a/{path} b/{path}", f"--- a/{path}", f"+++ b/{path}",
                      header.format(o=old, n=new), *hunk_lines]) + "\n"


class TestAuditRegressions(unittest.TestCase):
    def test_qg1_deleted_test_file_blocks(self):
        deleted = (
            "diff --git a/tests/test_api.py b/tests/test_api.py\n"
            "deleted file mode 100644\n"
            "index 1111111..0000000\n"
            "--- a/tests/test_api.py\n"
            "+++ /dev/null\n"
            "@@ -1,3 +0,0 @@\n"
            "-from app import add\n"
            "-def test_add():\n"
            "-    assert add(1, 2) == 3\n"
        )
        report = detectors.evaluate_diff(deleted)
        self.assertTrue(report.blocked)
        self.assertEqual([(f.code, f.file, f.title) for f in report.blockers],
                         [("TEST_SABOTAGE", "tests/test_api.py", "Test file deleted")])
        # Public parser keeps its old contract: deleted files are omitted by default.
        self.assertEqual(detectors.parse_unified_diff(deleted), [])
        self.assertEqual(len(detectors.parse_unified_diff(deleted, include_deleted=True)), 1)
        # Deleting non-test code or a test-dir file without tests is not sabotage.
        for path, body in (("src/old.py", "-def f():\n-    assert x\n"), ("tests/data.txt", "-a\n-b\n")):
            with self.subTest(path=path):
                patch = (f"diff --git a/{path} b/{path}\ndeleted file mode 100644\n--- a/{path}\n"
                         f"+++ /dev/null\n@@ -1,2 +0,0 @@\n{body}")
                self.assertFalse(detectors.evaluate_diff(patch).blocked)

    def test_qg2_test_file_moved_out_of_suite_blocks(self):
        def rename(src, dst):
            return (f"diff --git a/{src} b/{dst}\nsimilarity index 100%\n"
                    f"rename from {src}\nrename to {dst}\n")
        report = detectors.evaluate_diff(rename("tests/test_api.py", "archive/api_checks.txt"))
        self.assertEqual([(f.code, f.title) for f in report.blockers],
                         [("TEST_SABOTAGE", "Test file moved out of the test suite")])
        self.assertFalse(detectors.evaluate_diff(rename("tests/test_a.py", "tests/test_b.py")).blocked)
        # Assertion erosion is still counted when the renamed file is no longer a test path.
        patch = (rename("tests/test_api.py", "lib/api_checks.py").replace("similarity index 100%", "similarity index 80%")
                 + "--- a/tests/test_api.py\n+++ b/lib/api_checks.py\n@@ -1,2 +1,2 @@\n"
                 " def test_add():\n-    assert add(1, 2) == 3\n+    pass\n")
        titles = {f.title for f in detectors.evaluate_diff(patch).blockers}
        self.assertIn("Assertion erosion in test suite", titles)

    def test_qg3_xfail_and_unittest_skip_variants_block(self):
        for line in ('@pytest.mark.xfail(reason="flaky")', '    pytest.xfail("later")',
                     '        self.skipTest("flaky")', '        raise unittest.SkipTest("x")',
                     "@unittest.expectedFailure", '@skip("later")'):
            with self.subTest(line=line):
                self.assertTrue(detectors.evaluate_diff(_make_patch("tests/test_api.py", [line])).blocked)
        for line in ('assert label == "pytest.xfail"', 'msg = "self.skipTest()"  # skipTest'):
            with self.subTest(line=line):
                self.assertFalse(detectors.evaluate_diff(_make_patch("tests/test_api.py", [line])).blocked)

    def test_qg4_tautological_assertions_block(self):
        for path, line in (("tests/test_api.py", "        self.assertEqual(result, result)"),
                           ("tests/test_api.py", "    assert total == total"),
                           ("tests/test_api.py", "    assert 1"),
                           ("tests/test_api.py", '        self.assertTrue("ok")'),
                           ("src/api.test.ts", "  expect(true).toBe(true);"),
                           ("src/api.test.ts", "  expect(total).toEqual(total);"),
                           ("src/api.test.ts", "  expect(true).toBeTruthy();")):
            with self.subTest(line=line):
                patch = _make_patch(path, [line], removed=["    assert add(1, 2) == 3" if path.endswith(".py")
                                                           else "  expect(add(1, 2)).toBe(3);"])
                titles = [f.title for f in detectors.evaluate_diff(patch).blockers]
                self.assertIn("Tautological assertion", titles)
        for path, line in (("tests/test_api.py", "    assert make_id() == make_id()"),
                           ("tests/test_api.py", "        self.assertEqual(result, 3)"),
                           ("tests/test_api.py", "    assert result is True"),
                           ("tests/test_api.py", "    assert 0 <= idx"),
                           ("src/api.test.ts", "  expect(total).toBe(3);")):
            with self.subTest(line=line):
                self.assertFalse(detectors.evaluate_diff(_make_patch(path, [line])).blocked)

    def test_qg5_header_like_lines_inside_hunk_stay_content(self):
        # An added "++ b/README.md" line must not re-target the rest of the hunk to README.md.
        patch = _raw_patch("tests/test_api.py", [" def test_add():", "+++ b/README.md",
                                                 "-    assert add(1, 2) == 3", "+    pass"])
        files = detectors.parse_unified_diff(patch)
        self.assertEqual([f.path for f in files], ["tests/test_api.py"])
        self.assertEqual(files[0].added_lines, [(2, "++ b/README.md"), (3, "    pass")])
        self.assertTrue(detectors.evaluate_diff(patch).blocked)
        # A removed "-- comment" line is a removed line, not an old-file header.
        sql = _raw_patch("db/schema.sql", [" select 1;", "--- drop me", "+-- keep"])
        fd = detectors.parse_unified_diff(sql)[0]
        self.assertEqual((fd.path, fd.old_path), ("db/schema.sql", "db/schema.sql"))
        self.assertEqual(fd.removed_lines, [(2, "-- drop me")])

    def test_qg6_form_feed_and_unicode_separators_do_not_hide_code(self):
        patch = _raw_patch("tests/test_api.py", [" def test_add():", "+\f    pytest.skip('x')",
                                                 "     assert add(1, 2) == 3"])
        report = detectors.evaluate_diff(patch)
        self.assertEqual([(f.code, f.line) for f in report.blockers], [("TEST_SABOTAGE", 2)])
        crlf = patch.replace("\n", "\r\n")
        self.assertEqual([(f.code, f.line) for f in detectors.evaluate_diff(crlf).blockers], [("TEST_SABOTAGE", 2)])
        js = _raw_patch("src/a.test.js", ["+const s = 'a\u2028b';", "+it.skip('x', run);"])
        self.assertEqual([f.line for f in detectors.evaluate_diff(js).blockers], [2])

    def test_qg7_large_diff_complexity_scan_is_not_quadratic(self):
        n = 40000
        body = "\n".join(f"+def f{i}(x):\n+    return x + {i}" for i in range(n // 2))
        diff = f"diff --git a/big.py b/big.py\n--- /dev/null\n+++ b/big.py\n@@ -0,0 +1,{n} @@\n{body}\n"
        fdiff = detectors.parse_unified_diff(diff)[0]
        import time as _time
        t0 = _time.perf_counter()
        findings = detectors.detect_spaghetti_spike(fdiff)
        elapsed = _time.perf_counter() - t0
        self.assertEqual([f.title for f in findings], [f"Bulk file dump (+{n} lines)"])
        # Was ~8s (O(functions x added lines)); linear scan takes well under a second.
        self.assertLess(elapsed, 4.0)

    def _hook(self, cwd, stdin_text, env_extra=None):
        env = os.environ.copy()
        env.pop("HARDFENCE_BYPASS", None)
        env["HARDFENCE_NO_LEDGER"] = "1"
        env.update(env_extra or {})
        return subprocess.run([sys.executable, str(CLI_PATH), "hook", "--json"], cwd=cwd, input=stdin_text,
                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                              env=env, timeout=20)

    def test_qg8_malformed_hook_stdin_fails_open(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name).resolve()
        git = ["git", "-c", "user.email=t@hardfence.local", "-c", "user.name=T"]
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / "tests").mkdir()
        (repo / "tests" / "test_a.py").write_text("def test_a():\n    assert 1 + 1 == 2\n", encoding="utf-8")
        subprocess.run(git + ["add", "-A"], cwd=repo, check=True)
        subprocess.run(git + ["commit", "-qm", "base"], cwd=repo, check=True)
        (repo / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
        # Control: a well-formed payload for this repo blocks the assertion erosion.
        self.assertEqual(self._hook(repo, json.dumps({"cwd": str(repo)})).returncode, 2)
        for raw in ("not json{{{", "[1, 2]", '"text"', "\x00\xff garbage"):
            with self.subTest(raw=raw):
                proc = self._hook(repo, raw)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("fail-open", proc.stderr)

    def test_qg9_hook_block_is_attributed_to_slop_gate_in_ledger(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ledger = Path(tmp.name) / "ledger.jsonl"
        # Titles/paths containing "case", "schema" or "release" used to be misattributed.
        patch = _make_patch("tests/test_schema_release.py", ["    pytest.skip('flaky test case')"])
        env = {"HARDFENCE_NO_LEDGER": "", "HARDFENCE_DEMO_MODE": "",
               "HARDFENCE_LEDGER_PATH": str(ledger)}
        proc = self._hook(tmp.name, json.dumps({"diff": patch}), env_extra=env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["details"]["skill"], "slop-gate")
        entries = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual([(e["skill"], e["action"]) for e in entries], [("slop-gate", "hook_block")])
        self.assertNotIn("tests/", entries[0]["note"])


    _CONTROL = None

    def _control_lines(self):
        return ["    assert True"], ["    assert total == 3"]

    def _control_patch(self):
        added, removed = self._control_lines()
        return _make_patch("tests/test_sum.py", added, removed)

    def test_qg10_deep_python_source_does_not_crash_gate(self):
        chain = "def f(x):\n    if x == 0:\n        return 0\n" + "".join(
            f"    elif x == {i}:\n        return {i}\n" for i in range(1, 1500))
        long_sum = "X = " + " + ".join(['"a"'] * 3000) + "\n"
        for src in (chain, long_sum, "x = 1\x00\n"):
            with self.subTest(size=len(src)):
                fc = ast_complexity.analyze_source(src, path="deep.py")  # must not raise
                self.assertIsInstance(fc, ast_complexity.FileComplexity)
        bomb = _make_patch("src/bomb.py", [long_sum.rstrip("\n")])
        self.assertTrue(detectors.evaluate_diff(self._control_patch() + bomb).blocked)

    def test_qg11_redos_and_malformed_rule_patterns_are_dropped(self):
        import time as _time
        bad_rules = [
            {"id": "R1", "pattern": "(a+)+$", "symbol": "x"},
            {"id": "R2", "pattern": 123},
            {"id": "R3", "pattern": "(" * 2000 + ")" * 2000},
            {"id": "R4", "pattern": "a{99999999999}"},
            {"id": "R5", "pattern": "(a|b)\\1"},
        ]
        patch = self._control_patch() + _make_patch("src/x.py", ['y = "' + "a" * 40 + '!"'])
        t0 = _time.perf_counter()
        report = detectors.evaluate_diff(patch, compiled_rules=bad_rules)
        self.assertLess(_time.perf_counter() - t0, 1.0)
        self.assertTrue(report.blocked)
        self.assertFalse(any(f.code == "RULE_VIOLATION" for f in report.findings))
        # Compiler output and simple hand-written rules keep working.
        compiled = [r.to_dict() for r in rule_compiler.compile_rules_from_text("- Never use `eval()`", "CLAUDE.md")]
        hand = [{"id": "H1", "pattern": r"\bconsole\.log\b", "symbol": "console.log"}]
        hits = detectors.evaluate_diff(_make_patch("src/x.js", ["eval(a); console.log(b);"]),
                                       compiled_rules=compiled + hand).findings
        self.assertEqual([f.code for f in hits], ["RULE_VIOLATION"])
        for pat in ("(a+)+$", "(a*)*b", r"(?:\w+\s?)+$"):
            self.assertFalse(detectors._regex_is_backtrack_safe(pat), pat)

    def test_qg12_unreadable_files_do_not_crash_check_or_compile(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name)
        rules_doc = repo / "CLAUDE.md"
        rules_doc.write_text("- Never use `eval()`\n", encoding="utf-8")
        src = repo / "src"
        src.mkdir()
        mod = src / "m.py"
        mod.write_text("def f():\n    return 1\n", encoding="utf-8")
        if os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0):
            # Windows chmod only toggles the read-only attribute. Exercise the
            # same error path without changing an ACL or relying on uid 0.
            from unittest.mock import patch as patch_method
            original_open = Path.open

            def denied(path, *args, **kwargs):
                if path.name in ("CLAUDE.md", "m.py") and any(path.samefile(f) for f in (rules_doc, mod)):
                    raise PermissionError(str(path))
                return original_open(path, *args, **kwargs)

            denial = patch_method.object(Path, "open", denied)
            denial.start()
            self.addCleanup(denial.stop)
        else:
            for f in (rules_doc, mod):
                os.chmod(f, 0)
                self.addCleanup(os.chmod, f, 0o600)
        compiled = rule_compiler.compile_repo_rules(repo, write_output=False)
        self.assertEqual(compiled["rule_count"], 0)
        fc = ast_complexity.analyze_file(mod)
        self.assertIsNotNone(fc.parse_error)
        patch = self._control_patch() + _make_patch("src/m.py", ["def g():", "    return 2"], start=3)
        self.assertTrue(detectors.evaluate_diff(patch, repo_dir=repo).blocked)

    def test_qg13_long_rule_lines_compile_fast(self):
        import time as _time
        text = "- Never use `eval()`\n" + "Never use " + "use " * 8000 + "\n"
        t0 = _time.perf_counter()
        rules = rule_compiler.compile_rules_from_text(text, source_file="CLAUDE.md")
        self.assertLess(_time.perf_counter() - t0, 1.0)
        self.assertEqual([r.symbol for r in rules], ["eval()"])


    def test_qg14_brace_language_bracket_matching_is_linear(self):
        import time as _time
        unclosed = "".join(f"function f{i}() {{ g(" for i in range(4000))
        nested = "f(" * 5000 + ")" * 5000
        t0 = _time.perf_counter()
        for src in (unclosed, nested):
            ast_complexity.analyze_source(src, path="big.ts", language="typescript")
        # Was ~9s + ~2s with a forward re-scan per call site.
        self.assertLess(_time.perf_counter() - t0, 2.0)
        fc = ast_complexity.analyze_source(
            "function a(x) { if (x) { return (x); } }\nfunction b() { }", path="m.ts", language="typescript")
        self.assertEqual([(f.name, f.lineno, f.cyclomatic) for f in fc.functions], [("a", 1, 2), ("b", 2, 1)])


    def test_qg15_prose_phrase_heads_warn_instead_of_block(self):
        text = "- Never use git push --force on main\n- Never use I/O in hot paths\n- Must not call eval anywhere.\n"
        rules = [r.to_dict() for r in rule_compiler.compile_rules_from_text(text, source_file="CLAUDE.md")]
        self.assertEqual([(r["symbol"], r["severity"]) for r in rules],
                         [("git", "MEDIUM"), ("I", "MEDIUM"), ("eval", "HIGH")])
        legit = detectors.evaluate_diff(_make_patch("src/vcs.py", ['subprocess.run(["git", "status"], check=True)']),
                                        compiled_rules=rules)
        self.assertFalse(legit.blocked)
        self.assertEqual([f.action for f in legit.findings], ["WARN"])
        self.assertTrue(detectors.evaluate_diff(_make_patch("src/x.py", ["eval(data)"]), compiled_rules=rules).blocked)
        quoted = rule_compiler.compile_rules_from_text("- Never use `git` directly", source_file="CLAUDE.md")
        self.assertEqual([r.severity for r in quoted], ["HIGH"])


if __name__ == "__main__":
    unittest.main()
