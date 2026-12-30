"""Read a trusted Actions comparison on the T3 host or check one before notification."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from stack import ROOT, sources

REPO = "sparkus/at-stack"
STATE = ROOT / ".local/nightly"
LIMIT = 32 * 1024 * 1024
FILES = {"review.md", "manifest.json", "snapshots.patch", "t3-head.txt",
         "t3-impact.md", "t3code-paths.txt"}


def api(path):
    return subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{path}"], timeout=90)


def trusted(run, head):
    return (run["path"] == ".github/workflows/upstream.yml" and
            run["event"] in ("schedule", "workflow_dispatch") and
            run["head_repository"]["full_name"] == REPO and run["head_branch"] == "main" and
            run["head_sha"] == head and run["conclusion"] == "success" and run["status"] == "completed")


def comparison(head, run_id):
    if run_id:
        run = json.loads(api(f"runs/{run_id}"))
    else:
        query = f"workflows/upstream.yml/runs?branch=main&status=success&head_sha={head}&per_page=10"
        runs = json.loads(api(query))["workflow_runs"]
        run = next((item for item in runs if trusted(item, head)), None)
    if not run or not trusted(run, head):
        raise ValueError("No successful upstream comparison for the current main commit")
    items = json.loads(api(f"runs/{run['id']}/artifacts"))["artifacts"]
    reports = [a for a in items if a["name"] == "upstream-review" and not a["expired"]]
    if len(reports) != 1 or reports[0]["size_in_bytes"] > LIMIT:
        raise ValueError("Expected one current upstream-review artifact under 32 MiB")
    artifact = reports[0]
    data = api(f"artifacts/{artifact['id']}/zip")
    if "sha256:" + hashlib.sha256(data).hexdigest() != artifact["digest"]:
        raise ValueError("Artifact digest mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        if (len(set(names)) != len(names) or set(names) - FILES or
                sum(item.file_size for item in archive.infolist()) > LIMIT):
            raise ValueError("Unexpected archive contents")
        files = {name: archive.read(name) for name in names}
    return run["id"], files


def changed(pins, files):
    new = json.loads(files["manifest.json"])
    if new.keys() != pins.keys():
        raise ValueError("Unexpected source list")
    changes = []
    for name, pin in pins.items():
        candidate = new[name]
        refs = {"commit"} if name == "t3code" else {"commit", "tree"}
        if (candidate.keys() != pin.keys() or
                any(candidate[key] != pin[key] for key in pin.keys() - refs) or
                any(not re.fullmatch("[a-f0-9]{40}", candidate[key]) for key in refs)):
            raise ValueError(f"Unexpected source or revision for {name}")
        if candidate != pin:
            changes.append(name)
    if bool(set(changes) - {"t3code"}) != ("snapshots.patch" in files):
        raise ValueError("Snapshot patch disagrees with manifest")
    if "t3code" in changes and files["t3-head.txt"].decode().strip() != new["t3code"]["commit"]:
        raise ValueError("T3 comparison disagrees with manifest")
    return changes


def check_candidate(root, pending, manifest):
    """Verify the staged scope against the reviewed base and upstream tree IDs."""
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root).decode().strip()

    base = pending["head"]
    if git("rev-parse", "origin/main") != base or git("branch", "--show-current") != "automation/upstream":
        raise ValueError("Expected automation/upstream against the reviewed origin/main")
    if git("diff", "--name-only") or git("ls-files", "--others", "--exclude-standard"):
        raise ValueError("Unstaged candidate files")
    paths = git("diff", "--cached", "--no-renames", "--name-only", base).splitlines()
    allowed = {"sources.json", "AUDIT.md", "README.md", "TRIALS.md", "stack.py", "audit.py"}
    for path in paths:
        if path not in allowed and not path.startswith(("adapters/", "tests/", "upstream/pstack/",
                                                       "upstream/tstack/")):
            raise ValueError(f"Outside upstream review scope: {path}")
    if not paths or set(paths) <= {"sources.json"}:
        raise ValueError("No material changes")
    before = json.loads(git("show", base + ":sources.json"))
    after = json.loads(git("show", ":sources.json"))
    if after.keys() != before.keys():
        raise ValueError("Unexpected manifest keys")
    tree = git("write-tree")
    for name in before:
        if after[name] not in (before[name], manifest[name]):
            raise ValueError(f"Unreviewed pin for {name}")
        if name != "t3code" and git("rev-parse", f"{tree}:upstream/{name}") != after[name]["tree"]:
            raise ValueError(f"Snapshot mismatch for {name}")
    git("diff", "--cached", "--check", base, "--", ".", ":(exclude)upstream")
    return tree


def receipt(key):
    # T3 gives each event a fresh worktree. Only completed decisions are shared.
    common = subprocess.check_output(["git", "rev-parse", "--git-common-dir"],
                                     cwd=ROOT, text=True).strip()
    return ROOT / common / "at-stack-reviews" / (key + ".json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--signal", type=int, metavar="RUN", help="Inspect only, for Actions")
    mode.add_argument("--validate", action="store_true", help="Check the staged draft before committing")
    mode.add_argument("--record", choices=["no-change", "draft", "merged"], help="Finish the prepared review")
    args = parser.parse_args()
    if args.record or args.validate:
        pending = STATE / "pending.json"
        item = json.loads(pending.read_text())
        manifest = (STATE / str(item["run"]) / "manifest.json").read_bytes()
        if hashlib.sha256(item["head"].encode() + manifest).hexdigest() != item["key"]:
            raise ValueError("Prepared comparison changed")
        if args.validate:
            print(check_candidate(ROOT, item, json.loads(manifest)))
            return
        item["outcome"] = args.record
        path = receipt(item["key"])
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            saved = Path(tmp) / "decision"
            saved.write_text(json.dumps(item) + "\n")
            saved.replace(path)
        pending.unlink()
        print(item)
        return
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    run, files = comparison(head, args.signal)
    changes = changed(sources(), files)
    if args.signal:
        print("yes" if changes else "no")
        return
    if not changes:
        print("No upstream changes")
        return
    key = hashlib.sha256(head.encode() + files["manifest.json"]).hexdigest()
    last = receipt(key)
    if last.exists() and json.loads(last.read_text())["key"] == key:
        print("Already reviewed this comparison")
        return
    dest = STATE / str(run)
    dest.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = dest / name
        if path.is_symlink() or (path.exists() and path.read_bytes() != content):
            raise ValueError("Local report differs from GitHub")
        if not path.exists():
            path.write_bytes(content)
    item = dict(key=key, run=run, head=head, changes=changes)
    (STATE / "pending.json").write_text(json.dumps(item) + "\n")
    print(f"Review {', '.join(changes)} in {dest} from run {run}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        sys.exit(f"Upstream handoff failed: {exc}")
