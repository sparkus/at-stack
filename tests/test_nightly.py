import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import nightly
from stack import sources


class Handoff(unittest.TestCase):
    def setUp(self):
        self.head = "1" * 40
        self.run = dict(id=12, path=".github/workflows/upstream.yml", event="schedule",
                        head_repository={"full_name": nightly.REPO}, head_branch="main",
                        head_sha=self.head, conclusion="success", status="completed")

    def test_only_successful_current_main_comparisons(self):
        self.assertTrue(nightly.trusted(self.run, self.head))
        for field, bad in (("event", "pull_request"), ("head_branch", "other"),
                           ("head_repository", {"full_name": "someone/fork"}),
                           ("conclusion", "failure"), ("head_sha", "0" * 40),
                           ("path", ".github/workflows/test.yml")):
            self.assertFalse(nightly.trusted(dict(self.run, **{field: bad}), self.head))

    def archive(self, extra=None, corrupt=False):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("manifest.json", json.dumps(sources()))
            if extra:
                archive.writestr(extra, "unsafe")
        payload = data.getvalue()
        meta = dict(id=5, name="upstream-review", expired=False, size_in_bytes=len(payload),
                    digest="sha256:" + hashlib.sha256(payload).hexdigest())
        with patch.object(nightly, "api", side_effect=[
                json.dumps(self.run), json.dumps({"artifacts": [meta]}),
                payload + b"x" if corrupt else payload]):
            return nightly.comparison(self.head, 12)[1]

    def test_archive_integrity_and_file_allowlist(self):
        self.assertEqual(nightly.changed(sources(), self.archive()), [])
        with self.assertRaisesRegex(ValueError, "digest"):
            self.archive(corrupt=True)
        with self.assertRaisesRegex(ValueError, "contents"):
            self.archive("../escape")

    def test_changed_sources(self):
        candidate = sources()
        files = {}
        def check():
            files["manifest.json"] = json.dumps(candidate)
            return nightly.changed(sources(), files)
        candidate["t3code"]["commit"] = self.head
        files["t3-head.txt"] = self.head.encode()
        self.assertEqual(check(), ["t3code"])
        candidate["tstack"]["tree"] = "2" * 40
        with self.assertRaisesRegex(ValueError, "patch"):
            check()
        files["snapshots.patch"] = b"candidate"
        self.assertEqual(check(), ["tstack", "t3code"])
        candidate["tstack"]["repository"] = "https://example.invalid"
        with self.assertRaisesRegex(ValueError, "source"):
            check()

    def test_skip_completed_review_but_retry_interrupted_work(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "nightly"
            candidate = sources()
            candidate["t3code"]["commit"] = self.head
            files = {"manifest.json": json.dumps(candidate).encode(), "t3-head.txt": self.head.encode()}
            with patch.object(nightly, "STATE", state), patch.object(nightly, "receipt",
                    return_value=Path(directory) / "shared" / "receipt.json"), patch.object(nightly, "comparison",
                    return_value=(12, files)), patch("sys.stdout", new_callable=io.StringIO), \
                    patch("sys.argv", ["nightly.py"]):
                nightly.main()
                nightly.main()
                self.assertTrue((state / "pending.json").exists())
                with patch("sys.argv", ["nightly.py", "--record", "no-change"]):
                    nightly.main()
                self.assertFalse((state / "pending.json").exists())
                with patch.object(nightly, "STATE", Path(directory) / "fresh"):
                    nightly.main()
                    self.assertFalse(nightly.STATE.exists())

    def test_record_merged_outcome(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "nightly"
            saved = Path(directory) / "shared" / "receipt.json"
            candidate = sources()
            candidate["t3code"]["commit"] = self.head
            files = {"manifest.json": json.dumps(candidate).encode(), "t3-head.txt": self.head.encode()}
            with patch.object(nightly, "STATE", state), patch.object(nightly, "receipt",
                    return_value=saved), patch.object(nightly, "comparison",
                    return_value=(12, files)), patch("sys.stdout", new_callable=io.StringIO) as out, \
                    patch("sys.argv", ["nightly.py"]):
                nightly.main()
                with patch("sys.argv", ["nightly.py", "--record", "merged"]):
                    nightly.main()
                self.assertEqual(json.loads(saved.read_text())["outcome"], "merged")
                self.assertFalse((state / "pending.json").exists())
                nightly.main()
                self.assertIn("Already reviewed", out.getvalue())

    def test_draft_scope_and_snapshot_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, text=True).strip()
            git("init", "-q", "-b", "automation/upstream")
            folder = root / "upstream/pstack"
            folder.mkdir(parents=True)
            (folder / "file").write_text("original")
            git("add", "upstream")
            pin = {"pstack": {"tree": git("rev-parse", git("write-tree") + ":upstream/pstack")}}
            (root / "sources.json").write_text(json.dumps(pin))
            git("add", "sources.json")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-qm", "base", "--no-gpg-sign")
            git("update-ref", "refs/remotes/origin/main", "HEAD")
            item = {"head": git("rev-parse", "HEAD")}
            (root / "README.md").write_text("reviewed\n")
            git("add", "README.md")
            self.assertEqual(nightly.check_candidate(root, item, pin), git("write-tree"))
            (folder / "file").write_text("modified")
            git("add", "upstream")
            with self.assertRaisesRegex(ValueError, "Snapshot"):
                nightly.check_candidate(root, item, pin)
            (root / "nightly.py").write_text("unrelated")
            git("add", "nightly.py")
            with self.assertRaisesRegex(ValueError, "scope"):
                nightly.check_candidate(root, item, pin)
