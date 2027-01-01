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

    def test_t3_change_proposes_concrete_reviews_without_touching_pins(self):
        before = self.pin.copy()
        (self.remote / "threadSubagents.ts").write_text("changed")
        (self.remote / "pullRequestWatch.ts").write_text("changed")
        self.commit()
        with patch.object(maintenance, "inventory"), patch.object(
                maintenance, "sources", return_value={"t3code": self.pin}):
            with contextlib.redirect_stdout(io.StringIO()):
                maintenance.review(self.output)
        report = (self.output / "t3-impact.md").read_text()
        self.assertIn("skills/arena/SKILL.md", report)
        self.assertIn("skills/recall/SKILL.md", report)
        self.assertIn("playbooks/babysit.md", report)
        self.assertNotIn("skills/make-bot-ui", report)
        self.assertIn(report.strip(), (self.output / "review.md").read_text())
        self.assertEqual(self.pin, before)
        manifest = json.loads((self.output / "manifest.json").read_text())
        self.assertEqual(manifest["t3code"]["commit"], self.git("rev-parse", "HEAD"))
        self.assertFalse((self.output / "snapshots.patch").exists())

    def test_unknown_t3_changes_still_get_reviewed(self):
        report = maintenance.impact(["apps/web/sidebar/style.css"])
        self.assertIn("manually", report)
        self.assertNotIn("skills/", report)

    def test_html_toolkit_changes_route_to_visuals(self):
        report = maintenance.impact(["apps/server/src/mcp/toolkits/html/tools.ts"])
        self.assertIn("### visuals", report)
        self.assertIn("skills/poteto-mode/playbooks/prototype.md", report)
        self.assertIn("skills/ketchup/SKILL.md", report)

    def test_thread_toolkit_changes_route_to_history(self):
        report = maintenance.impact(["apps/server/src/mcp/toolkits/thread/tools.ts"])
        self.assertIn("### history", report)
        self.assertIn("skills/recall/SKILL.md", report)
        self.assertIn("skills/poteto-mode/playbooks/session-pickup.md", report)

    def test_thread_links_route_to_history(self):
        report = maintenance.impact(["packages/shared/src/threadLinks.ts"])
        self.assertIn("### history (1 changed paths)", report)
        self.assertIn("skills/recall/SKILL.md", report)
        self.assertIn("skills/poteto-mode/playbooks/session-pickup.md", report)
        self.assertNotIn("### agents", report)
        self.assertNotIn("unmatched lines", report)

    def test_project_toolkit_and_launch_notices_route_to_agents_and_history(self):
        toolkit = ["apps/server/src/mcp/toolkits/project/tools.ts",
                   "apps/server/src/mcp/toolkits/project/handlers.ts"]
        notices = "apps/server/src/mcp/LaunchNotices.ts"
        for path in toolkit:
            report = maintenance.impact([path])
            self.assertIn("### agents (1 changed paths)", report)
            self.assertIn("### history (1 changed paths)", report)
            self.assertIn("skills/arena/SKILL.md", report)
            self.assertIn("skills/recall/SKILL.md", report)
        report = maintenance.impact([notices])
        self.assertIn("### agents (1 changed paths)", report)
        self.assertNotIn("### history", report)
        report = maintenance.impact([*toolkit, notices])
        self.assertIn("### agents (3 changed paths)", report)
        self.assertIn("### history (2 changed paths)", report)
        self.assertNotIn("unmatched lines", report)

    def test_environment_toolkit_and_peer_forwarding_route_to_agents(self):
        paths = ["apps/server/src/mcp/toolkits/environment/tools.ts",
                 "apps/server/src/peer/PeerForwarding.ts",
                 "apps/server/src/peer/handoff/ThreadHandoff.ts"]
        for changed in (paths, *([path] for path in paths)):
            with self.subTest(changed=changed):
                report = maintenance.impact(changed)
                self.assertIn(f"### agents ({len(changed)} changed paths)", report)
                self.assertIn("skills/arena/SKILL.md", report)
                self.assertNotIn("### history", report)
                self.assertNotIn("unmatched lines", report)

    def test_peer_link_requests_and_links_route_to_agents(self):
        paths = ["apps/server/src/peer/PeerLinkRequests.ts",
                 "apps/server/src/peer/PeerLinks.ts"]
        for changed in (paths, *([path] for path in paths)):
            with self.subTest(changed=changed):
                report = maintenance.impact(changed)
                self.assertIn(f"### agents ({len(changed)} changed paths)", report)
                self.assertIn("skills/arena/SKILL.md", report)
                self.assertNotIn("### history", report)
                self.assertNotIn("unmatched lines", report)

    def test_merge_request_and_merged_list_page_route_to_pr(self):
        paths = ["apps/server/src/sourceControl/mergedListPage.ts",
                 "packages/source-control-gitlab/src/server/gitLabMergeRequestJson.ts"]
        for changed in (paths, *([path] for path in paths)):
            report = maintenance.impact(changed)
            self.assertIn(f"### pr ({len(changed)} changed paths)", report)
            self.assertIn("skills/poteto-mode/playbooks/babysit.md", report)
            self.assertIn("skills/poteto-mode/playbooks/worktree-cleanup.md", report)

    def test_attachment_toolkit_remote_question_and_runtime_instructions_routing(self):
        paths = ["apps/server/src/mcp/toolkits/attachment/tools.ts",
                 "apps/server/src/peer/remoteQuestion.ts"]
        for changed in (paths, *([path] for path in paths)):
            with self.subTest(changed=changed):
                report = maintenance.impact(changed)
                self.assertIn(f"### agents ({len(changed)} changed paths)", report)
                self.assertIn("skills/arena/SKILL.md", report)
                self.assertNotIn("### history", report)
                self.assertNotIn("unmatched lines", report)
        report = maintenance.impact(["packages/provider-core/src/server/runtimeInstructions.ts"])
        for tag in ("pr", "models"):
            self.assertIn(f"### {tag} (1 changed paths)", report)
        self.assertIn("skills/poteto-mode/playbooks/babysit.md", report)
        self.assertNotIn("unmatched lines", report)

    def test_mcp_schema_model_and_thread_workspace_paths_route(self):
        for tag, skill, paths in (
                ("agents", "skills/arena/SKILL.md",
                 ["apps/server/src/mcp/advertisedJsonSchema.ts", "apps/server/src/mcp/McpToolAccess.ts"]),
                ("models", "skills/setup-pstack/SKILL.md",
                 ["packages/contracts/src/model.ts", "packages/shared/src/model.ts"]),
                ("worktrees", "skills/poteto-mode/playbooks/worktree-cleanup.md",
                 ["apps/server/src/project/ThreadWorkspaceService.ts"])):
            for changed in (paths, *([path] for path in paths)):
                with self.subTest(changed=changed):
                    report = maintenance.impact(changed)
                    self.assertIn(f"### {tag} ({len(changed)} changed paths)", report)
                    self.assertEqual(report.count("### "), 1)
                    self.assertIn(skill, report)
                    self.assertNotIn("unmatched lines", report)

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
        self.assertFalse((self.output / "manifest.json").exists())
        self.assertFalse((self.output / "snapshots.patch").exists())
