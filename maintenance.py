"""Compare upstream Git trees and prepare a review patch without checking out remote code."""

import difflib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from audit import impact
from stack import ROOT, inventory, sources


def git(directory, *args):
    return subprocess.check_output(["git", *args], cwd=directory, timeout=180)


def inspect_source(name, pin, output):
    old, url = pin["commit"], pin["repository"]
    head = git(ROOT, "ls-remote", "--exit-code", url, "HEAD").decode().split()[0]
    if old == head:
        return "unchanged", b""
    compare = f"{url.removesuffix('.git')}/compare/{old}...{head}"
    with tempfile.TemporaryDirectory() as tmp:
        git(tmp, "init", "--bare", "-q")
        git(tmp, "remote", "add", "origin", url)
        git(tmp, "fetch", "--quiet", "--depth=1", "--filter=blob:none",
            "--no-tags", "origin", old, head)
        if name == "t3code":
            paths = git(tmp, "diff", "--no-renames", "--name-status", old, head)
            if not paths:
                return "repository moved, files unchanged", b""
            (output / "t3-head.txt").write_text(head + "\n")
            (output / "t3code-paths.txt").write_bytes(paths)
            names = [line.partition("\t")[2] for line in paths.decode().splitlines()]
            (output / "t3-impact.md").write_text(impact(names))
            return f"[review {len(paths.splitlines())} changed paths]({compare})", b""

        def tree(ref):
            return git(tmp, "rev-parse", ref + ":" + pin["path"]).decode().strip()

        if tree(old) != pin["tree"]:
            raise ValueError(f"{name} pin does not match its upstream commit")
        new_tree = tree(head)
        if new_tree == pin["tree"]:
            return "repository moved, skill tree unchanged", b""
        changes = git(tmp, "diff", "--binary", "--no-renames", "--no-ext-diff",
                      f"--src-prefix=a/upstream/{name}/", f"--dst-prefix=b/upstream/{name}/",
                      pin["tree"], new_tree)
        pin.update(commit=head, tree=new_tree)
        return f"[review snapshot changes]({compare})", changes


def review(output):
    inventory()
    output.mkdir(parents=True, exist_ok=False)
    pins = {name: pin.copy() for name, pin in sources().items()}
    lines = ["## @stack upstream review", ""]
    changes = []
    errors = []
    for name, pin in pins.items():
        try:
            message, patch = inspect_source(name, pin, output)
            if patch:
                changes.append(patch)
        except (subprocess.SubprocessError, OSError, ValueError) as error:
            errors.append(name)
            print(f"{name}: {error}", file=sys.stderr)
            message = "check failed, see run log"
        lines.append(f"- **{name}** {message}")
    if changes and not errors:
        diff = difflib.unified_diff(
            (ROOT / "sources.json").read_text().splitlines(True),
            (json.dumps(pins, indent=2) + "\n").splitlines(True),
            "a/sources.json", "b/sources.json",
        )
        patch = output / "snapshots.patch"
        patch.write_bytes(b"".join(changes) + "".join(diff).encode())
        git(ROOT, "apply", "--check", str(patch.resolve()))
        lines.extend(["", "Inspect snapshots.patch before applying it. T3 requires a separate adapter review."])
    if (output / "t3-impact.md").exists():
        lines.extend(["", (output / "t3-impact.md").read_text().strip()])
    report = "\n".join(lines) + "\n"
    (output / "review.md").write_text(report)
    print(report)
    if errors:
        raise ValueError("Failed checks: " + ", ".join(errors))
    # Keep the platform comparison independent of the patch to the skill trees.
    if (output / "t3-head.txt").exists():
        pins["t3code"]["commit"] = (output / "t3-head.txt").read_text().strip()
    (output / "manifest.json").write_text(json.dumps(pins, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 maintenance.py NEW_OUTPUT_DIRECTORY")
    review(Path(sys.argv[1]))
