import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import stack
from adapters import port


class Fidelity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = stack.build()
        cls.source = stack.ROOT / "upstream"

    def test_catalog(self):
        catalog = stack.inventory()
        self.assertEqual(list(catalog.values()).count("pstack"), 60)
        self.assertEqual(list(catalog.values()).count("tstack"), 10)
        self.assertEqual(set(catalog), {p.parent.name for p in self.bundle.glob("skills/*/SKILL.md")})
        self.assertEqual(len(list(self.bundle.glob("skills/poteto-mode/playbooks/*.md"))), 22)

    def test_every_skill_and_support_file(self):
        edits = port.edits(self.source / "pstack")
        for name, pack in stack.inventory().items():
            source = self.source / pack / "skills" / name
            built = self.bundle / "skills" / name
            with self.subTest(skill=name):
                if pack == "tstack":
                    self.assertEqual(stack.git_tree(source), stack.git_tree(built))
                    continue
                self.assertEqual((built / "T3.md").resolve(), self.bundle / "T3.md")
                for path in source.rglob("*"):
                    if path.is_file():
                        copy = built / path.relative_to(source)
                        data = copy.read_bytes()
                        if path == source / "SKILL.md":
                            self.assertEqual(data.count(stack.POINTER.encode()), 1)
                            data = data.replace(stack.POINTER.encode(), b"", 1)
                        key = path.relative_to(self.source / "pstack").as_posix()
                        expected = edits[key][1].encode() if key in edits else path.read_bytes()
                        self.assertEqual(data, expected, path)
                        self.assertEqual(copy.stat().st_mode & 0o100, path.stat().st_mode & 0o100)
        for path in (self.source / "pstack/agents").glob("*"):
            key = "agents/" + path.name
            expected = edits[key][1].encode() if key in edits else path.read_bytes()
            self.assertEqual((self.bundle / key).read_bytes(), expected)

    def test_changed_pin_stops_build(self):
        pins = stack.sources()
        pins["pstack"]["tree"] = "0" * 40
        with patch.object(stack, "sources", return_value=pins):
            with self.assertRaisesRegex(ValueError, "pinned Git tree"):
                stack.build()

    def test_modified_output_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "T3.md").write_text("changed")
            with self.assertRaisesRegex(ValueError, "Generated files changed"):
                stack.check_bundle(self.bundle, out)

    def test_build_is_repeatable(self):
        self.assertEqual(stack.build(), self.bundle)


class ProjectLinks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="stack project ")
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        self.skills = self.project / ".agents/skills"

    def test_round_trip_for_each_harness(self):
        for harness, folder in stack.HARNESS.items():
            with self.subTest(harness=harness):
                skills = self.project / folder / "skills"
                self.assertEqual(stack.link_skills(self.project, harness, dry_run=True), 70)
                self.assertFalse(skills.exists())
                self.assertEqual(stack.link_skills(self.project, harness), 70)
                self.assertEqual(stack.link_skills(self.project, harness), 0)
                self.assertTrue((skills / "poteto-mode/T3.md").is_file())
                self.assertTrue((skills / "poteto-mode/playbooks/bug-fix.md").is_file())
                self.assertTrue((skills / "babysit-pr/scripts/pr-wait").stat().st_mode & 0o100)
                # A user replaced one link. Never remove the replacement.
                replaced = skills / "full-stop"
                replaced.unlink()
                replaced.symlink_to(self.project / "unrelated")
                self.assertEqual(stack.link_skills(self.project, harness, remove=True, dry_run=True), 69)
                self.assertEqual(stack.link_skills(self.project, harness, remove=True), 69)
                self.assertEqual(list(skills.iterdir()), [replaced])
                self.assertEqual(stack.link_skills(self.project, harness, remove=True), 0)

    def test_conflict_leaves_project_alone(self):
        self.skills.mkdir(parents=True)
        (self.skills / "poteto-mode").mkdir()
        (self.skills / "full-send").symlink_to("broken")
        with self.assertRaisesRegex(ValueError, "full-send, poteto-mode"):
            stack.link_skills(self.project, "codex")
        self.assertEqual(len(list(self.skills.iterdir())), 2)

    def test_no_writes_through_redirected_directory(self):
        (self.project / ".agents").symlink_to(self.project)
        with self.assertRaisesRegex(ValueError, "redirected"):
            stack.link_skills(self.project, "codex")

    def test_partial_install_rolls_back(self):
        symlink = Path.symlink_to

        def interrupt(path, target, **kwargs):
            if path.parent == self.skills and list(self.skills.iterdir()):
                raise OSError("interrupted")
            symlink(path, target, **kwargs)

        with patch.object(Path, "symlink_to", interrupt):
            with self.assertRaisesRegex(OSError, "interrupted"):
                stack.link_skills(self.project, "codex")
        self.assertEqual(list(self.skills.iterdir()), [])
