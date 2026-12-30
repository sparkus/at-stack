"""Exercise dispatch against changing capacity and competing resource claims."""

import json
import re
import subprocess
import sys
import unittest

import stack
from adapters.dispatch import plan


class Dispatch(unittest.TestCase):
    def test_refill_without_batch_barrier(self):
        tasks = {str(i): {"routes": ["native", "t3"], "writes": [f"file{i}"]} for i in range(12)}
        self.assertEqual(len(plan(tasks, 3, 9)["launch"]), 12)
        first = plan(tasks, 3, 2)
        self.assertEqual([job["route"] for job in first["launch"].values()],
                         ["t3"] * 2 + ["native"] * 3)
        self.assertEqual(set(first["launch"]), {"0", "1", "2", "3", "4"})
        self.assertEqual(list(first["waiting"].values()), ["capacity"] * 7)
        for key in first["launch"]:
            tasks[key]["state"] = "running"
        self.assertFalse(plan(tasks, 0, 0)["launch"])
        tasks["0"]["state"] = "done"
        self.assertEqual(list(plan(tasks, 1, 0)["launch"]), ["5"])
        tasks["5"]["state"] = "running"
        for i in range(6, 12):
            self.assertEqual(list(plan(tasks, 0, None)["launch"]), [str(i)])
            tasks[str(i)]["state"] = "running"
        self.assertFalse(plan(tasks, 0, None)["launch"])

    def test_mixed_fanout_orders_t3_before_native(self):
        guide = (stack.build() / "T3.md").read_text()
        example = json.loads(re.search(r'```json\n(.*?)\n```', guide, re.S).group(1))
        mixed = {"native_free": 3, "t3_free": 2, "tasks": {
            "local": {"routes": ["native"]}, "either": {"routes": ["native", "t3"]},
            "isolated": {"routes": ["t3"]}, "spill": {"routes": ["native", "t3"]},
            "shell": {"routes": ["native"]}}}
        for snapshot, expected in (
                (example, [("tests", "t3"), ("code", "native")]),
                (mixed, [("isolated", "t3"), ("spill", "t3"), ("local", "native"),
                         ("shell", "native"), ("either", "native")])):
            launch = plan(**snapshot)["launch"]
            self.assertEqual([(name, job["route"]) for name, job in launch.items()], expected)
        self.assertIn("Start async `t3` (`delegate_task`) launches before any blocking native "
                      "`Agent` calls", guide)

    def test_keep_native_slot_for_native_only_and_respect_unavailable_route(self):
        tasks = {"either": {"routes": ["native", "t3"]}, "pinned": {"routes": []},
                 "local": {"routes": ["native"]}, "isolated": {"routes": ["t3"]}}
        result = plan(tasks, 1, 2)
        self.assertEqual(result["waiting"], {"pinned": "no eligible provider"})
        self.assertEqual(result["launch"]["either"]["route"], "t3")
        self.assertEqual(result["launch"]["local"]["route"], "native")
        self.assertEqual(result["launch"]["isolated"]["route"], "t3")
        self.assertFalse(plan(tasks, 12, 12, single_thread=True)["launch"])

    def test_readers_can_overlap_but_writers_need_sole_access(self):
        tasks = {"a": {"state": "running", "reads": ["src"]},
                 "b": {"routes": ["native"], "writes": ["src"]},
                 "c": {"routes": ["native"], "reads": ["src"]},
                 "d": {"routes": ["native"], "writes": ["tests"]}}
        self.assertEqual(set(plan(tasks, 5, 0)["launch"]), {"c", "d"})
        tasks["a"]["state"] = "done"
        self.assertEqual(set(plan(tasks, 5, 0)["launch"]), {"b", "d"})
        tasks["b"]["state"] = "running"
        self.assertEqual(set(plan(tasks, 5, 0)["launch"]), {"d"})
        tasks["c"]["state"] = "running"
        with self.assertRaisesRegex(ValueError, "Conflicting running"):
            plan(tasks, 5, 0)

    def test_replacement_and_independent_review(self):
        tasks = {"fix": {"state": "failed", "routes": ["native"]},
                 "review": {"routes": ["t3"], "verify": "fix"}}
        self.assertEqual(plan(tasks, 1, 1)["waiting"], {"fix": "failed", "review": "prerequisite"})
        for state in ("running", "done"):
            tasks["review"]["state"] = state
            with self.assertRaisesRegex(ValueError, "Unmet prerequisite"):
                plan(tasks, 1, 1)
        tasks["review"]["state"] = "pending"
        tasks["fix"]["state"] = "pending"
        self.assertEqual(list(plan(tasks, 1, 1)["launch"]), ["fix"])
        tasks["fix"]["state"] = "done"
        self.assertEqual(plan(tasks, 1, 1)["launch"], {"review": {"route": "t3", "independent": True}})
        tasks["review"]["writes"] = ["src"]
        with self.assertRaisesRegex(ValueError, "read-only"):
            plan(tasks, 1, 1)

    def test_invalid_plans_fail_closed(self):
        for task in ({"after": ["missing"]}, {"verify": "a"}, {"routes": ["unknown"]},
                     {"writes": "src"}, {"write": ["src"]}, {"state": "finished"}):
            with self.subTest(task=task), self.assertRaises(ValueError):
                plan({"a": {"routes": ["t3"], **task}}, 1, 1)
        for count in (-1, True, 0.5):
            with self.assertRaises(ValueError):
                plan({}, 0, count)

    def test_installed_instructions_and_stdin_example(self):
        root = stack.build()
        guide = (root / "T3.md").read_text()
        example = re.search(r'```json\n(.*?)\n```', guide, re.S).group(1)
        result = json.loads(subprocess.check_output(
            [sys.executable, "-B", "dispatch.py"], cwd=root, input=example, text=True))
        self.assertEqual(result["waiting"], {"review": "prerequisite"})
        self.assertEqual(result["launch"]["tests"]["route"], "t3")
        for book in ("feature", "bug-fix", "autopilot-full"):
            self.assertIn("dispatch.py", (root / f"skills/poteto-mode/playbooks/{book}.md").read_text())
        for skill in ("arena", "swarm"):
            self.assertIn("dispatch.py", (root / f"skills/{skill}/SKILL.md").read_text())
        self.assertIn("three read-only delegates", (root / "skills/council/SKILL.md").read_text())
        self.assertIn("One reviewer at a time", (root / "skills/sol-loop/SKILL.md").read_text())
