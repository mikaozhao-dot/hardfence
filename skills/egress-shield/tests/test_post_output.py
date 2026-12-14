"""Synthetic Bash output only. Never contact a provider or create a decoy."""
import hashlib
import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import egress_firewall_hook as firewall

FAKE = "AKIA" + "EXAMPLE0" * 2
DIGEST = hashlib.sha256(FAKE.encode()).hexdigest()


class TestPostOutput(unittest.TestCase):
    def run_post(self, output, digest="", bypass="", **overrides):
        event = dict(hook_event_name="PostToolUse", tool_name="Bash", tool_response=output)
        event.update(overrides)
        out, err = io.StringIO(), io.StringIO()
        env = {"HARDFENCE_CANARY_SHA256": digest, "HARDFENCE_BYPASS": bypass}
        with patch.dict(os.environ, env), redirect_stdout(out), redirect_stderr(err), \
                patch.object(firewall, "collect_local_fingerprint") as collector:
            self.assertEqual(firewall.run_hook(json.dumps(event)), 0)
            collector.assert_not_called()
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn(FAKE, out.getvalue())
        self.assertNotIn(DIGEST, out.getvalue())
        return json.loads(out.getvalue() or "{}")

    def test_entire_result_replaced(self):
        result = self.run_post(dict(stdout=FAKE, stderr="unrelated", interrupted=True,
                                    originalOutput=FAKE, isImage=True, extra="private"))
        self.assertEqual(result["hookSpecificOutput"], {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": {"stdout": "[Hardfence: sensitive Bash output withheld]",
                                  "stderr": "", "interrupted": True, "isImage": False},
        })
        self.assertNotIn("decision", result)

    def test_stderr_alone(self):
        result = self.run_post(dict(stdout="ok", stderr="warning " + FAKE))
        self.assertIn("updatedToolOutput", result["hookSpecificOutput"])

    def test_large_output_and_multiline_key(self):
        text = "x" * 100000 + "\n-----BEGIN RSA PRIVATE KEY-----\nprivate-body"
        result = self.run_post(dict(stdout=text))
        self.assertIn("hookSpecificOutput", result)
        self.assertNotIn("private-body", json.dumps(result))

    def test_credential_assignments(self):
        for field in ("aws_secret_access_key", "AWS_SESSION_TOKEN", "API_KEY"):
            with self.subTest(field=field):
                result = self.run_post(dict(stdout=field + " = " + "abcd" * 10))
                self.assertIn("hookSpecificOutput", result)

    def test_clean_and_input_only_unchanged(self):
        self.assertEqual(self.run_post(dict(stdout="file exists", stderr=""), tool_input={"command": FAKE}), {})

    def test_unsupported_results(self):
        for output in (None, [], FAKE, {}, {"stdout": 1, "stderr": None}):
            self.assertEqual(self.run_post(output), {})
        self.assertEqual(self.run_post(dict(stdout=FAKE), tool_name="Read"), {})
        self.assertEqual(self.run_post(dict(stdout=FAKE), hook_event_name="PostToolUseFailure"), {})

    def test_matching_decoy_alongside_other_key(self):
        result = self.run_post(dict(stdout="sk-proj-" + "x" * 25, stderr=FAKE), DIGEST.upper())
        self.assertIn("decoy", result["systemMessage"])
        self.assertIn("updatedToolOutput", result["hookSpecificOutput"])

    def test_malformed_or_wrong_digest_still_redacts(self):
        for digest in ("", "invalid", "0" * 64, "é" * 64):
            result = self.run_post(dict(stdout=FAKE), digest)
            self.assertNotIn("decoy", result["systemMessage"])
            self.assertIn("updatedToolOutput", result["hookSpecificOutput"])

    def test_bypass(self):
        self.assertEqual(self.run_post(dict(stdout=FAKE), bypass="1"), {})

    def test_ignore_expired_result(self):
        with patch.object(firewall, "hook_expired", return_value=True):
            self.assertEqual(self.run_post(dict(stdout=FAKE)), {})
