import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import maintenance
from stack import git_tree


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.remote = self.root / "origin"
        self.remote.mkdir()
        self.output = self.root / "report"
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "uploadpack.allowFilter", "true")
        self.path = self.remote / "pstack"
        self.path.mkdir()
        (self.path / "hello").write_text("original\n")
        self.commit()
        self.pin = {"repository": self.remote.as_uri(), "path": "pstack",
                    "tree": git_tree(self.path).hex(), "commit": self.git("rev-parse", "HEAD")}

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.remote, text=True).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-q", "--no-gpg-sign", "-m", "Fixture")

    def test_other_plugin_does_not_trigger_snapshot_update(self):
        (self.remote / "other").write_text("irrelevant")
        self.commit()
        status, change = maintenance.inspect_source("pstack", self.pin, self.output)
        self.assertIn("skill tree unchanged", status)
        self.assertFalse(change)

    def test_patch_applies_and_reproduces_exact_tree(self):
        before = json.dumps({"pstack": self.pin}, indent=2) + "\n"
        (self.root / "sources.json").write_text(before)
        dest = self.root / "upstream/pstack"
        dest.mkdir(parents=True)
        (dest / "hello").write_text("original\n")
        (self.path / "hello").unlink()
        script = self.path / "new file"
        script.write_bytes(b"\0binary")
        script.chmod(0o755)
        self.commit()
        with patch.object(maintenance, "ROOT", self.root), patch.object(maintenance, "inventory"), \
                patch.object(maintenance, "sources", return_value=json.loads(before)):
            with contextlib.redirect_stdout(io.StringIO()):
                maintenance.review(self.output)
        self.assertEqual((self.root / "sources.json").read_text(), before)
        self.assertTrue((dest / "hello").exists())
        maintenance.git(self.root, "apply", str(self.output / "snapshots.patch"))
        manifest = json.loads((self.root / "sources.json").read_text())
        self.assertEqual(git_tree(dest), git_tree(self.path))
        self.assertEqual(manifest["pstack"]["tree"], git_tree(dest).hex())
        self.assertEqual(manifest["pstack"]["commit"], self.git("rev-parse", "HEAD"))

    def test_failure_reports_remaining_sources_without_partial_patch(self):
        with patch.object(maintenance, "inventory"), patch.object(maintenance, "inspect_source",
                side_effect=[ValueError("missing pin"), ("review", b"partial"), ("unchanged", b"")]):
            with self.assertRaisesRegex(ValueError, "pstack"), \
                    contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                maintenance.review(self.output)
        report = (self.output / "review.md").read_text()
        self.assertIn("check failed", report)
        self.assertIn("**t3code** unchanged", report)
        self.assertFalse((self.output / "snapshots.patch").exists())
