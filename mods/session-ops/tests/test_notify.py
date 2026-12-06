import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "actions"))
import notify_session

TEXT = "Batch 3 PR #41 was merged from the panel. Move its items to shipped."


def run_main(*argv):
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["notify_session.py", *argv]), redirect_stdout(out):
        notify_session.main()
    return json.loads(out.getvalue())


class NotifySessionTest(unittest.TestCase):
    def test_dry_prompt_names_the_ref_and_never_carries_the_text(self):
        p = notify_session.prompt("ab12cd", TEXT, dry=True)
        self.assertIn("[ab12cd]", p)
        self.assertNotIn(TEXT, p)
        self.assertNotIn("SendMessage", p)

    def test_prompt_carries_the_text_unchanged_between_msg_markers(self):
        text = "line one\n  line two with {braces} and <tags>"
        p = notify_session.prompt("ab12cd", text, dry=False)
        self.assertIn("[ab12cd]", p)
        self.assertEqual(p.split("<msg>\n", 1)[1].split("\n</msg>", 1)[0], text)

    def test_main_passes_the_built_prompt_to_claude(self):
        done = subprocess.CompletedProcess([], 0, stdout="OK\n", stderr="")
        with mock.patch("notify_session.subprocess.run", return_value=done) as run:
            res = run_main("--peer", "ab12cd", "--text", TEXT)
        self.assertEqual(res, {"ok": True, "result": "OK"})
        argv = run.call_args.args[0]
        self.assertEqual(argv[0], "claude")
        self.assertEqual(argv[-1], notify_session.prompt("ab12cd", TEXT, dry=False))

    def test_claude_timeout_is_not_ok(self):
        with mock.patch("notify_session.subprocess.run", side_effect=subprocess.TimeoutExpired("claude", 180)):
            res = run_main("--peer", "ab12cd", "--text", TEXT)
        self.assertFalse(res["ok"])
        self.assertTrue(res["result"].startswith("ERROR"))

    def test_error_reply_is_not_ok(self):
        done = subprocess.CompletedProcess([], 0, stdout="checking\nERROR no peer with that ref\n", stderr="")
        with mock.patch("notify_session.subprocess.run", return_value=done):
            res = run_main("--peer", "ab12cd", "--text", TEXT, "--dry")
        self.assertEqual(res, {"ok": False, "result": "ERROR no peer with that ref"})


if __name__ == "__main__":
    unittest.main()
