import json
import subprocess
import sys
import tempfile
import unittest

import stack
from adapters import models


def provider(pid, model, knob):
    return {"providerInstanceId": pid, "canRunChildTask": True, "canRunCrossProviderChildTask": True,
            "models": [{"id": model, "options": [
                {"id": knob, "values": list(models.EFFORT)},
                {"id": "fastMode", "values": [True, False]},
            ]}]}


class Routing(unittest.TestCase):
    def setUp(self):
        self.opus = provider("a", "claude-opus-5-5", "effort")
        self.gemini = provider("b", "gemini-4-neon", "thought_level")
        self.fable = provider("c", "claude-fable-5-2", "effort")
        self.catalog = {"inheritedModel": "gpt-example", "inheritedProviderInstanceId": "local",
                        "providers": [self.opus, self.gemini, self.fable]}

    def test_all_upstream_roles_resolve_in_bundle(self):
        bundle = stack.build()
        self.assertEqual(len(models.defaults()), 9)
        for role in models.defaults():
            with self.subTest(role=role), tempfile.TemporaryDirectory() as home:
                out = subprocess.check_output(
                    [sys.executable, "-B", "models.py", "--role", role], cwd=bundle,
                    input=json.dumps(self.catalog), text=True, env={"HOME": home})
                self.assertEqual(json.loads(out), models.resolve(self.catalog, {}, role))

    def test_budget_and_supported_effort(self):
        choice = models.resolve(self.catalog, {"budget": "small"}, "bug-fix")["targets"][0]
        self.assertEqual(choice["options"], {"effort": "medium", "fastMode": True})
        self.gemini["models"][0]["options"][0]["values"] = ["medium", "high"]
        panel = models.resolve(self.catalog, {}, "arena runners")
        self.assertEqual(panel["targets"][-1]["options"], {"thought_level": "high"})
        self.assertTrue(panel["notes"])

    def test_judge_uses_vendor_not_provider(self):
        self.catalog["inheritedModel"] = "claude-fable-5-2"
        judge = models.resolve(self.catalog, {}, models.JUDGE)
        self.assertEqual([t["model"] for t in judge["targets"]], ["gemini-4-neon"])
        self.gemini["canRunChildTask"] = False
        with self.assertRaisesRegex(ValueError, "different vendor"):
            models.resolve(self.catalog, {}, models.JUDGE)

    def test_panel_reports_missing_models_and_requires_two_seats(self):
        self.gemini["canRunCrossProviderChildTask"] = False
        panel = models.resolve(self.catalog, {}, "interrogate reviewers")
        self.assertEqual(len(panel["targets"]), 2)
        self.assertIn("gemini", panel["notes"][0])
        self.fable["canRunChildTask"] = False
        with self.assertRaisesRegex(ValueError, "at least 2"):
            models.resolve(self.catalog, {}, "arena runners")

    def test_never_switch_an_explicit_model_or_option(self):
        target = {"providerInstanceId": "local", "model": "gpt-example",
                  "options": {"reasoningEffort": "high"}}
        settings = {"roles": {"bug-fix": [target]}}
        with self.assertRaisesRegex(ValueError, "no runnable"):
            models.resolve(self.catalog, settings, "bug-fix")
        self.catalog["providers"].append(provider("local", "gpt-example", "reasoningEffort"))
        self.assertEqual(models.resolve(self.catalog, settings, "bug-fix")["targets"], [target])
        target["options"]["reasoningEffort"] = "impossible"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            models.resolve(self.catalog, settings, "bug-fix")

    def test_shared_model_routes_to_the_only_provider_with_fast_mode(self):
        other = provider("d", "claude-opus-5-5", "thought_level")
        other["models"][0]["options"] = [{"id": "thought_level", "values": ["low", "medium", "high"]}]
        self.catalog["providers"].insert(0, other)
        self.assertEqual(models.resolve(self.catalog, {}, "bug-fix")["targets"], [{
            "providerInstanceId": "a", "model": "claude-opus-5-5",
            "options": {"effort": "xhigh", "fastMode": True},
        }])
        panel = models.resolve(self.catalog, {}, "arena runners")
        self.assertEqual([target["providerInstanceId"] for target in panel["targets"]], ["c", "a", "b"])
        self.assertEqual(panel["notes"], [])

    def test_incompatible_providers_are_not_ambiguous(self):
        self.opus["models"][0]["options"].pop()
        other = provider("d", "claude-opus-5-5", "thought_level")
        other["models"][0]["options"][0]["values"] = []
        self.catalog["providers"].append(other)
        with self.assertRaisesRegex(models.Unavailable, "unsupported option fastMode"):
            models.resolve(self.catalog, {}, "bug-fix")

    def test_ambiguous_and_inherited(self):
        self.catalog["providers"].append(provider("d", "claude-opus-5-5", "effort"))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            models.resolve(self.catalog, {}, "bug-fix")
        config = {"roles": {"bug-fix": ["inherit-parent"]}}
        self.assertEqual(models.resolve(self.catalog, config, "bug-fix")["targets"], [{}])
