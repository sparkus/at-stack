"""Translate setup-pstack roles to T3 targets using only the supplied catalog."""

import argparse
import json
import re
import sys
from pathlib import Path

EFFORT = ("low", "medium", "high", "xhigh")
BUDGET = {"large": 0, "medium": 1, "small": 2}
JUDGE = "arena cross-judge pool"
PANELS = {"arena runners", "interrogate reviewers"}
CONFIG = Path.home() / ".config/at-stack/roles.json"


def defaults():
    root = Path(__file__).resolve().parent
    if root.name == "adapters":
        root = root.parent / "upstream/pstack"
    text = (root / "skills/setup-pstack/SKILL.md").read_text()
    _, marker, tail = text.partition("# budget: large (xhigh)\n")
    if not marker:
        raise ValueError("Review the role table in setup-pstack")
    example = tail.split("\n```")[0]
    roles = {}
    for line in example.splitlines():
        role, values = line.split(": ", 1)
        roles[role] = values.split(", ")
    if not PANELS.union({JUDGE, "bug-fix"}).issubset(roles):
        raise ValueError("Review the role table in setup-pstack")
    return roles


def vendor(model):
    prefix = model.removeprefix("cursor-").split("-")[0]
    return {"claude": "anthropic", "gemini": "google", "gpt": "openai"}.get(prefix)


class Unavailable(ValueError):
    """An upstream seat cannot be filled from this catalog."""


def target_for(choice, catalog, budget):
    if choice in ("inherit-parent", "auto"):
        return {}, []
    if isinstance(choice, str):
        match = re.fullmatch(r"(.+)-(low|medium|high|xhigh)(-fast)?", choice)
        if not match:
            raise ValueError(f"Expected a model with effort or an explicit target: {choice}")
        model, level, fast = match.groups()
        effort = EFFORT[max(0, EFFORT.index(level) - BUDGET[budget])]
        options = {"fastMode": True} if fast else {}
        provider_id = None
    elif isinstance(choice, dict) and set(choice) <= {"providerInstanceId", "model", "options"}:
        provider_id = choice.get("providerInstanceId")
        model, options = choice.get("model"), choice.get("options", {})
        if not all(isinstance(s, str) and s for s in (provider_id, model)) or not isinstance(options, dict):
            raise ValueError("Explicit targets need providerInstanceId, model and valid options")
        effort = None
    else:
        raise ValueError("Invalid role choice")

    matches = []
    failures = []
    for provider in catalog["providers"]:
        pid = provider["providerInstanceId"]
        if provider_id and provider_id != pid:
            continue
        if provider.get("canRunChildTask") is not True:
            continue
        if pid != catalog.get("inheritedProviderInstanceId") and provider.get("canRunCrossProviderChildTask") is not True:
            continue
        for item in provider["models"]:
            if item["id"] != model:
                continue
            try:
                matches.append(provider_target(pid, item, effort, options.copy()))
            except Unavailable as exc:
                failures.append(str(exc))
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise Unavailable(f"{model}: ambiguous provider")
    if failures:
        raise Unavailable(" / ".join(dict.fromkeys(failures)))
    reason = "no runnable match in this catalog"
    if any(p.get("omittedModels") for p in catalog["providers"]):
        reason += " (catalog shortened, check omitted models)"
    raise Unavailable(f"{model}: {reason}")


def provider_target(pid, item, effort, options):
    model = item["id"]
    allowed = {o["id"]: o["values"] for o in item.get("options") or []}
    notes = []
    if effort:
        key = next((k for k in ("reasoningEffort", "effort", "thought_level") if k in allowed), None)
        levels = EFFORT[:EFFORT.index(effort) + 1]
        selected = next((v for v in reversed(levels) if v in allowed.get(key, [])), None)
        if not selected:
            raise Unavailable(f"{model}: no supported effort at or below {effort}")
        if selected != effort:
            notes.append(f"{model}: using {selected} instead of {effort}")
        options[key] = selected
    for key, value in options.items():
        if type(value) not in (str, bool) or value not in allowed.get(key, []):
            raise Unavailable(f"{model}: unsupported option {key}")
        if key in ("reasoningEffort", "effort", "thought_level") and value not in EFFORT:
            raise ValueError(f"{model}: effort outside pstack's low to xhigh range")
    return {"providerInstanceId": pid, "model": model, "options": options}, notes


def resolve(catalog, config, role):
    roles = defaults()
    if not isinstance(config, dict) or set(config) - {"roles", "budget"}:
        raise ValueError("Use only budget and roles in the configuration")
    budget = config.get("budget", "large")
    custom = config.get("roles", {})
    if budget not in BUDGET or not isinstance(custom, dict) or set(custom) - set(roles):
        raise ValueError("Invalid budget or unknown role")
    choices = custom.get(role, roles[role])
    if not isinstance(choices, list) or not choices or (role not in PANELS | {JUDGE} and len(choices) != 1):
        raise ValueError(f"Invalid number of choices for {role}")
    targets, notes = [], []
    for choice in choices:
        try:
            target, changes = target_for(choice, catalog, budget)
        except Unavailable as exc:
            if role != JUDGE and (role not in PANELS or role in custom):
                raise
            notes.append(str(exc))
            continue
        if role == JUDGE:
            parent = catalog.get("inheritedModel")
            if not target:
                notes.append("An inherited model cannot judge")
                continue
            if not parent:
                notes.append("Unknown parent model. Vendor check did not run.")
            elif not vendor(parent) or vendor(target["model"]) in (None, vendor(parent)):
                notes.append(f"{target['model']}: different vendor not established")
                continue
        notes.extend(changes)
        targets.append(target)
        if role == JUDGE:
            break
    minimum = 2 if role in PANELS else 1
    if len(targets) < minimum:
        raise ValueError(f"{role} needs at least {minimum} eligible target(s). " + " / ".join(notes))
    return {"role": role, "targets": targets, "notes": notes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=defaults(), required=True)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    config = args.config or CONFIG
    if not args.config and not config.exists() and config.with_name("pstack-models.md").exists():
        raise ValueError("Confirm migration of pstack-models.md to roles.json with setup-pstack")
    settings = json.loads(config.read_text()) if args.config or config.exists() else {}
    print(json.dumps(resolve(json.load(sys.stdin), settings, args.role)))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, OSError, ValueError) as exc:
        sys.exit(f"Cannot resolve role: {exc}")
