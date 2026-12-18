"""Read-only Git evidence. PR and T3 thread ownership require separate checks."""

import argparse
import json
import os
import subprocess
from pathlib import Path


def git(repo, *args):
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=repo,
                                   stderr=subprocess.DEVNULL)


def records(data):
    for block in data.split(b"\0\0"):
        if block:
            fields = {}
            for field in block.split(b"\0"):
                key, _, value = os.fsdecode(field).partition(" ")
                fields[key] = value
            yield fields


def inspect(repo, base):
    current = Path(os.fsdecode(git(repo, "rev-parse", "--show-toplevel")[:-1])).resolve()
    target = None
    for ref in [base] if base else ["origin/HEAD", "origin/main", "origin/master"]:
        try:
            target = git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip().decode()
            break
        except subprocess.CalledProcessError:
            continue
    for index, entry in enumerate(records(git(repo, "worktree", "list", "--porcelain", "-z"))):
        path = Path(entry["worktree"])
        flags = [k for k in ("bare", "detached", "locked", "prunable") if k in entry]
        if index == 0:
            flags.append("primary")
        if path.resolve() == current:
            flags.append("current")
        row = dict(path=str(path), branch=entry.get("branch"), head=entry.get("HEAD"),
                   base=ref, baseSha=target, holds=flags, merged=None, dirty=None,
                   required=["verify PR", "verify active and pinned threads", "recheck Git"])
        if not target:
            flags.append("unknown base")
        try:
            if git(path, "rev-parse", "HEAD").strip().decode() != entry.get("HEAD"):
                raise ValueError("head changed")
            row["dirty"] = bool(git(path, "status", "--porcelain", "-z", "--untracked-files=all",
                                    "--ignored", "--ignore-submodules=none"))
            if row["dirty"]:
                flags.append("tracked, untracked or ignored files")
            if target:
                row["merged"] = git(path, "merge-base", entry["HEAD"], target).strip().decode() == entry["HEAD"]
                if not row["merged"]:
                    flags.append("unmerged")
            row["commitTime"] = int(git(path, "show", "-s", "--format=%ct", "HEAD"))
            row["sizeKiB"] = int(subprocess.check_output(["du", "-sk", str(path)]).split()[0])
        except (OSError, ValueError, subprocess.CalledProcessError):
            flags.append("incomplete evidence")
        yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-b", "--base")
    parser.add_argument("repo", nargs="?", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        for item in inspect(args.repo, args.base):
            print(json.dumps(item))
    except (OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
