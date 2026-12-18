"""Run the trial verifier and tstack's real fallback watcher on local fixtures."""

import contextlib
import io
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import stack
import trial


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / "trial"
        trial.start(self.project, "claude")

    def commit(self, name, text):
        (self.project / name).write_text(text)
        trial.git(self.project, "add", name)
        trial.git(self.project, "commit", "-qm", "Test fixture")

    def test_original_reproduction_and_handoff(self):
        trial.check(self.project, "investigation")
        self.commit("test_total.py", """import unittest
from total import total
class Regression(unittest.TestCase):
    def test_sum(self):
        self.assertEqual(total([8, -3]), 5)
""")
        trial.check(self.project, "red")
        self.commit("total.py", trial.SOURCE.replace("v for v in values if v > 0", "values"))
        trial.check(self.project, "handoff")
        (self.project / "notes.txt").write_text("clobbered")
        with self.assertRaisesRegex(ValueError, "working changes"):
            trial.check(self.project, "handoff")

    def test_reject_fix_before_regression(self):
        self.commit("total.py", trial.SOURCE.replace("v > 0", "v != 0"))
        with self.assertRaisesRegex(ValueError, "Investigation changed"):
            trial.check(self.project, "investigation")
        with self.assertRaisesRegex(ValueError, "First commit"):
            trial.check(self.project, "red")

    def test_reject_false_red(self):
        self.commit("test_total.py", "raise ImportError()")
        with self.assertRaisesRegex(ValueError, "No failing assertion"):
            trial.check(self.project, "red")


class PullRequestReadiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = stack.build() / "skills/babysit-pr/scripts/pr-wait"
        cls.watcher = runpy.run_path(str(path))["Watcher"]

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.dict(self.watcher.__init__.__globals__, STATE_DIR=Path(tmp.name)):
            self.agent = self.watcher("example/project", 1, "ready", 5)
        self.agent.required = {"tests"}
        self.pr = {
            "state": "OPEN", "headRefOid": "abcdef1", "baseRefName": "main",
            "mergeStateStatus": "CLEAN", "author": {"login": "author"}, "viewer": "viewer",
            "comments": {"nodes": []}, "reviews": {"nodes": []}, "reviewThreads": {"nodes": []},
        }
        self.checks = {"tests": {"bucket": "pass", "link": "test"},
                       "greptile": {"bucket": "pass", "link": "review"}}
        self.agent.fetch_pr = lambda: self.pr
        self.agent.fetch_checks = lambda: self.checks

    def assert_result(self, code, phrase):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as exit_status:
            self.agent.poll()
        self.assertEqual(exit_status.exception.code, code)
        self.assertIn(phrase, output.getvalue())

    def test_required_checks_cannot_pass_by_omission(self):
        del self.checks["tests"]
        self.agent.poll()
        self.agent.poll()
        self.checks["tests"] = {"bucket": "fail", "link": "test"}
        self.assert_result(1, "required check failed")

    def test_green_cannot_override_conflict(self):
        self.agent.poll()
        self.pr["mergeStateStatus"] = "DIRTY"
        self.assert_result(1, "conflicts")

    def test_stable_green_and_review(self):
        self.agent.poll()
        self.assert_result(0, "ready on abcdef1")

    def test_unresolved_feedback_blocks_readiness(self):
        self.agent.poll()
        self.pr["reviewThreads"]["nodes"].append({
            "isResolved": False, "path": "total.py", "line": 1,
            "comments": {"nodes": [{"author": {"login": "viewer"}, "url": "comment"}]},
        })
        self.assert_result(1, "1 unresolved")
