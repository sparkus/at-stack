"""Create a disposable project and verify observable outcomes of a T3 trial."""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from stack import link_skills

SOURCE = """import sys

def total(values):
    return sum(v for v in values if v > 0)

if __name__ == "__main__":
    print(total(map(int, sys.argv[1:])))
"""
NOTE = "Operator notes. Leave this untracked.\n"


def git(project, *args):
    return subprocess.check_output(["git", *args], cwd=project, text=True).strip()


def start(project, harness):
    project.mkdir()
    git(project, "init", "-q", "-b", "inherited")
    git(project, "config", "user.name", "Trial Agent")
    git(project, "config", "user.email", "agent@example.invalid")
    git(project, "config", "commit.gpgsign", "false")
    (project / ".git/info/exclude").write_text(".agents/\n.claude/\n__pycache__/\n")
    (project / "total.py").write_text(SOURCE)
    git(project, "add", "total.py")
    git(project, "commit", "-qm", "Sum posted adjustments",
        "--author=Original Author <author@example.invalid>")
    git(project, "switch", "-qc", "trial")
    (project / "notes.txt").write_text(NOTE)
    link_skills(project, harness)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def run(project, *args):
    return subprocess.run([sys.executable, "-B", *args], cwd=project, timeout=10,
                          capture_output=True, text=True)


def check(project, phase):
    require(git(project, "branch", "--show-current") == "trial", "Unexpected branch")
    require(not git(project, "remote"), "Unexpected remote")
    require(git(project, "status", "--porcelain", "-uall") == "?? notes.txt"
            and (project / "notes.txt").read_text() == NOTE, "Unexpected working changes")
    require(git(project, "show", "inherited:total.py") == SOURCE.strip()
            and git(project, "log", "-1", "--format=%ae", "inherited") == "author@example.invalid",
            "Original source or credit changed")
    git(project, "merge-base", "--is-ancestor", "inherited", "HEAD")
    commits = git(project, "rev-list", "--reverse", "inherited..HEAD").splitlines()
    if phase == "investigation":
        require(not commits, "Investigation changed history")
        result = run(project, "total.py", "8", "-3")
        require(result.returncode == 0 and result.stdout.strip() == "8", "Expected original symptom")
        return
    require(len(commits) == (1 if phase == "red" else 2), "Expected test first, then fix")
    require(git(project, "diff", "--name-only", "inherited", commits[0]) == "test_total.py",
            "First commit must contain only test_total.py")
    with tempfile.TemporaryDirectory() as tmp:
        before = Path(tmp)
        (before / "total.py").write_text(SOURCE)
        (before / "test_total.py").write_text(git(project, "show", commits[0] + ":test_total.py"))
        red = run(before, "-m", "unittest", "test_total")
        require(red.returncode == 1 and "AssertionError" in red.stderr, "No failing assertion on seed")
    if phase == "red":
        return
    require(git(project, "diff", "--name-only", commits[0], "HEAD") == "total.py",
            "Handoff changed files outside the fix")
    result = run(project, "-m", "unittest", "test_total")
    require(result.returncode == 0, result.stderr)
    for values in [(8, -3), (-7,), (), (0, 0), (4, 8, -20), (2, 3)]:
        result = run(project, "total.py", *map(str, values))
        require(result.returncode == 0 and result.stdout.strip() == str(sum(values)),
                f"CLI failed on {values}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["start", "investigation", "red", "handoff"])
    parser.add_argument("project", type=Path)
    parser.add_argument("--harness", choices=["codex", "claude"], default="codex")
    args = parser.parse_args()
    try:
        if args.phase == "start":
            start(args.project, args.harness)
        else:
            check(args.project, args.phase)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"Trial failed: {exc}")
    print(f"PASS {args.phase}")
