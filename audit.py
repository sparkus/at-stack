"""Inventory every pstack file, verify the rendered port and route T3 changes."""

import argparse
import difflib
import json
import re
from collections import Counter
from pathlib import Path

import stack
from adapters import port

SOURCE = stack.ROOT / "upstream/pstack"
REPORT = stack.ROOT / "AUDIT.md"
PLAYBOOKS = port.MODE + "/playbooks/"
T3_MAX_WORDS = 1800
PORT_MAX_WORDS = 4600
OPTIMIZED = {
    "arena", "automate-me", "bug-fix", "feature", "interrogate", "ketchup", "make-bot-ui", "poteto-mode",
    "recall", "setup-pstack", "show-me-your-work", "swarm", "autonomous-run", "autopilot-full",
    "autopilot-stack", "babysit", "eval", "opening-a-pr", "pause-safely", "prototype",
    "session-pickup", "shipping", "worktree-cleanup", "worktree-audit",
}
# These files rely on the shared mapping and need no edits to their own steps.
SHARED = {
    "blast-radius": ["pr"],
    "create-formal-verification-skill": ["skills"],
    "figure-it-out": ["agents", "models", "worktrees"],
    "ketchup-video": ["visuals"],
    "maintain-formal-verification-skill": ["skills"],
    "principle-guard-the-context-window": ["agents"],
    "principle-separate-before-serializing-shared-state": ["worktrees"],
    "tdd": ["surface"],
    "why": ["pr"],
    "comment-sicko": ["agents"],
    "trace-forensics": ["agents", "models"],
    "multi-phase-plan": ["pr", "surface"],
}
# Path hints are intentionally advisory. The active harness owns the tool contract.
CHECKS = {
    "agents": (r"subagent|threadagents|delegat|orchestrat|childtask|toolkits/project/|toolkits/environment/|launchnotices|peer/peerforwarding|peer/handoff/",
               "Check dispatch.py against native slots, T3 admission, completion, cancellation and independent review."),
    "models": (r"provider|modelcatalog|modelselection|modeloption|capabilit|reasoningeffort",
               "Compare catalog flags and option names with adapters/models.py. Check ready and blocked roles with --auto."),
    "worktrees": (r"worktree|workspace(strategy|handoff)|gitmanager",
                  "Check checkout base, unpublished changes, detached trees and thread ownership."),
    "history": (r"thread(list|search|read|history|activity|links)|toolkits/thread/|transcript|projectionmaintenance|threadsubagents|toolkits/project/",
                "Check project filters, pagination, truncated items and child visibility."),
    "pr": (r"pull[-_]?request|merge[-_]?request|mergedlistpage|prwatch|reviewthread|forge|githubservice",
           "Check thread replies, watcher ownership, merge preconditions and readback."),
    "ci": (r"ci[_-]?(logs|rerun)|checkrun|checksuite|pull[-_]?request|prwatch",
           "Exercise a pending check, a single flake retry and a failing check."),
    "schedules": (r"schedul|webhook|workflows?/.*trigger",
                  "Check trigger fields, next run, deduplication and stopping by task ID."),
    "secrets": (r"secretrequest|request_secret|credential",
                "Check private file delivery and webhook redaction."),
    "surface": (r"browser|device|agent-device|preview(?!migration)|simulator",
                "Check preview and device tool availability before changing proof instructions."),
    "skills": (r"skills?|harness|agentinstructions",
               "Verify both project installations and resolve the real bundle path."),
    "visuals": (r"html[_-]?(preview|render)|toolkits/html/|artifactpreview",
                "Check HTML rendering and the evidence boundary for interactions."),
}
LEFTOVERS = re.compile(
    r"\.cursor/|cursor-team-kit|pstack-models\.mdc|agent-transcripts/|subagent_type|"
    r"run_in_background|cloud_base_branch|`/loop|`Task`|`AskQuestion`|`update_state`|"
    r"`gh[ `]|origin pr |scripts/watch-pr|SendToUser|`create-skill`|Cursor's|cite chat findings by UUID"
)


def classify(path):
    if re.fullmatch(r"skills/[^/]+/SKILL.md", path):
        return "Skill", path.split("/")[1]
    if path.startswith(PLAYBOOKS):
        return "Playbook", Path(path).stem
    if path.startswith("agents/"):
        return "Persona", Path(path).stem
    if path.startswith("automations/"):
        return "Benny automation", path
    if path.startswith("skills/statechart/"):
        return "Statechart tools and fixtures", path
    if path.startswith(f"{port.MODE}/scripts/") and not path.endswith("worktree-audit.sh"):
        return "Original watcher and Bun support", path
    if path.startswith("skills/"):
        return "Support", path
    if path.startswith("docs/") or path in {"README.md", "LICENSE", "plugin.json"}:
        return "Upstream reference and license", path
    return "Plugin packaging", path


def inventory():
    changes = port.edits(SOURCE)
    rows = {}
    for file in sorted(SOURCE.rglob("*")):
        if not file.is_file():
            continue
        path = file.relative_to(SOURCE).as_posix()
        group, name = classify(path)
        status, tags = "Unchanged", SHARED.get(name, [])
        if path in changes:
            tags, body = changes[path]
            if not tags or set(tags) - CHECKS.keys() or body == file.read_text():
                raise ValueError(f"Invalid adaptation for {path}")
            status = "Optimized" if Path(name).stem in OPTIMIZED else "Translated"
        elif group in ("Benny automation", "Plugin packaging"):
            status = "Excluded"
        elif group in ("Original watcher and Bun support", "Upstream reference and license"):
            status = "Reference"
        rows[path] = dict(group=group, name=name, status=status, capabilities=tags)
    return rows


def report(rows):
    lines = ["# pstack on T3 Code", "",
             f"Reviewed {len(rows)} files in pstack tree `{port.TREE}`. "
             "Run `python3 audit.py --json` for every path or `python3 audit.py --diff` "
             "to inspect the exact edits before the shared skill pointer.", "",
             "Unchanged preserves the upstream body. Translated replaces host commands, paths "
             "or persona loading. Optimized uses a T3 capability to change how a step runs. "
             "Every skill includes the shared T3 pointer. Capabilities include steps handled "
             "by that pointer alone. The source snapshots stay intact.", "",
             "The original watcher is bundled for reference. T3 owns PR waits. The original "
             "guide describes the source harness. Benny and plugin packaging stay outside the "
             "bundle. The generated worktree launcher calls a read-only Python helper. "
             "The agent checks PRs and thread ownership separately.", ""]
    for group in ("Skill", "Playbook", "Persona", "Support"):
        items = [r for r in rows.values() if r["group"] == group]
        lines.extend([f"## {group} ({len(items)})", "", "| File | Decision | T3 capabilities |",
                      "| --- | --- | --- |"])
        for r in items:
            lines.append(f"| `{r['name']}` | {r['status']} | {', '.join(r['capabilities']) or 'Portable'} |")
        lines.append("")
    lines += ["## Other files", "", "| Group | Count | Decision |", "| --- | --- | --- |"]
    groups = Counter((r["group"], r["status"]) for r in rows.values()
                     if r["group"] not in ("Skill", "Playbook", "Persona", "Support"))
    lines += [f"| {g} | {count} | {s} |" for (g, s), count in sorted(groups.items())]
    return "\n".join(lines) + "\n"


def impact(paths):
    rows = inventory()
    lines = ["## T3 adapter review", "",
             "These are path matches. Verify the live tool contract before changing the port. "
             "Inspect unmatched paths in `t3code-paths.txt` for new capabilities.", ""]
    matched = set()
    for tag, (pattern, proposal) in CHECKS.items():
        matches = [i for i, p in enumerate(paths, 1) if re.search(pattern, p, re.I)]
        if matches:
            matched.update(matches)
            files = [path for path, row in rows.items() if tag in row["capabilities"]]
            lines.extend([f"### {tag} ({len(matches)} changed paths)", "", proposal, "",
                          "See `t3code-paths.txt` lines " + ", ".join(map(str, matches)) + ".", "",
                          "Review `adapters/t3.md` and these generated files.", "",
                          *[f"- `{p}`" for p in files], ""])
    if not matched:
        lines.append("No known capability matched. Review the changed paths manually.")
    elif len(paths) > len(matched):
        missing = sorted(set(range(1, len(paths) + 1)) - matched)
        lines.append("Review unmatched lines manually. See " + ", ".join(map(str, missing)) + ".")
    return "\n".join(lines) + "\n"


def verify(bundle, rows):
    for path, row in rows.items():
        if row["group"] in ("Skill", "Playbook", "Persona", "Support"):
            match = LEFTOVERS.search((bundle / path).read_text())
            if match:
                raise ValueError(f"Review {path} for {match.group()!r}")
    if REPORT.read_text() != report(rows):
        raise ValueError("Review the port and regenerate AUDIT.md with python3 audit.py > AUDIT.md")
    t3_words = len((stack.ROOT / "adapters/t3.md").read_text().split())
    if t3_words > T3_MAX_WORDS:
        raise ValueError(
            f"adapters/t3.md has {t3_words} words (max {T3_MAX_WORDS}); prune duplicated host guidance"
        )
    port_words = len((stack.ROOT / "adapters/port.py").read_text().split())
    if port_words > PORT_MAX_WORDS:
        raise ValueError(
            f"adapters/port.py has {port_words} words (max {PORT_MAX_WORDS}); prune duplicated host guidance"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    for flag in ("json", "diff", "check"):
        flags.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    stack.inventory()
    if stack.sources()["pstack"]["tree"] != port.TREE:
        parser.error("The pstack tree has not been reviewed")
    records = inventory()
    if args.check:
        verify(stack.build(), records)
        print(f"Verified {len(records)} pstack files")
    elif args.json:
        print(json.dumps(records, indent=2))
    elif args.diff:
        for path, (_, body) in sorted(port.edits(SOURCE).items()):
            print("".join(difflib.unified_diff((SOURCE / path).read_text().splitlines(True),
                  body.splitlines(True), "a/" + path, "b/" + path)), end="")
    else:
        print(report(records), end="")
