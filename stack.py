"""Build and link @stack skills without modifying either source tree."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from adapters import port

ROOT = Path(__file__).resolve().parent
HARNESS = {"codex": ".agents", "claude": ".claude"}
POINTER = (
    "\nIn T3 Code, read [the @stack adapter](T3.md) once per bundle in the current context. "
    "Apply its mapping to all linked playbooks and agent briefs.\n"
)


def git_tree(directory):
    """Reproduce the upstream Git tree ID, including executable bits."""
    def object_id(kind, data):
        header = f"{kind} {len(data)}\0".encode()
        return hashlib.sha1(header + data).digest()

    entries = []
    for path in directory.iterdir():
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in snapshot: {path}")
        name = path.name.encode()
        if path.is_dir():
            mode, digest, key = b"40000", git_tree(path), name + b"/"
        elif path.is_file():
            mode = b"100755" if path.stat().st_mode & 0o100 else b"100644"
            digest, key = object_id("blob", path.read_bytes()), name
        else:
            raise ValueError(f"Unsupported entry: {path}")
        entries.append((key, mode + b" " + name + b"\0" + digest))
    return object_id("tree", b"".join(value for _, value in sorted(entries)))


def sources():
    return json.loads((ROOT / "sources.json").read_text())


def inventory():
    pins = sources()
    skills = {}
    for pack in ("pstack", "tstack"):
        source = ROOT / "upstream" / pack
        if git_tree(source).hex() != pins[pack]["tree"]:
            raise ValueError(f"{pack} differs from its pinned Git tree. Check upstream/ and sources.json.")
        for path in sorted((source / "skills").glob("*/SKILL.md")):
            name = path.parent.name
            header = path.read_text().split("---\n", 2)
            if (len(header) != 3 or header[0] or
                    f"name: {name}" not in header[1].splitlines() or
                    not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)):
                raise ValueError(f"Check skill name and frontmatter in {path}")
            if name in skills:
                raise ValueError(f"Duplicate skill: {name}")
            skills[name] = pack
    return skills


def render(out, skills):
    pstack = ROOT / "upstream/pstack"
    if sources()["pstack"]["tree"] != port.TREE:
        raise ValueError("Review adapters/port.py against the new pstack tree before building")
    for folder in ("skills", "agents", "docs"):
        shutil.copytree(pstack / folder, out / folder)
    for filename in ("README.md", "LICENSE", "plugin.json"):
        shutil.copy2(pstack / filename, out / filename)
    tstack = ROOT / "upstream/tstack"
    shutil.copy2(tstack / "LICENSE", out / "LICENSE.tstack")
    shutil.copy2(ROOT / "adapters/t3.md", out / "T3.md")
    shutil.copy2(ROOT / "adapters/models.py", out / "models.py")
    shutil.copy2(ROOT / "adapters/dispatch.py", out / "dispatch.py")
    for path, (_, body) in port.edits(pstack).items():
        (out / path).write_text(body)
    shutil.copy2(ROOT / "adapters/worktrees.py", out / port.MODE / "scripts/worktrees.py")
    for name, pack in skills.items():
        dest = out / "skills" / name
        if pack == "tstack":
            shutil.copytree(tstack / "skills" / name, dest)
            continue
        skill = dest / "SKILL.md"
        header, body = skill.read_bytes().split(b"\n---\n", 1)
        skill.write_bytes(header + b"\n---\n" + POINTER.encode() + body)
        (dest / "T3.md").symlink_to("../../T3.md")


def build():
    skills = inventory()
    builds = ROOT / "build"
    builds.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=builds) as tmp:
        stage = Path(tmp) / "bundle"
        render(stage, skills)
        # Versioned directories keep installed links stable across builds.
        digest = hashlib.sha256()
        pins = sources()
        for name in ("pstack", "tstack"):
            digest.update(pins[name]["tree"].encode())
        for path in (ROOT / "adapters/t3.md", ROOT / "adapters/models.py", Path(__file__),
                     ROOT / "adapters/worktrees.py", ROOT / "adapters/dispatch.py", Path(port.__file__)):
            digest.update(path.read_bytes())
        bundle = builds / digest.hexdigest()[:16]
        if bundle.exists():
            check_bundle(stage, bundle)
        else:
            stage.rename(bundle)
    return bundle


def check_bundle(expected, actual):
    def files(base):
        for path in base.rglob("*"):
            if path.is_symlink():
                yield path.relative_to(base), path.readlink()
            elif path.is_file():
                yield path.relative_to(base), (path.read_bytes(), path.stat().st_mode & 0o100)

    if actual.is_symlink() or dict(files(expected)) != dict(files(actual)):
        raise ValueError(f"Generated files changed in {actual}. Inspect and move the bundle before rebuilding.")


def owned(link):
    if not link.is_symlink():
        return False
    target = link.readlink()
    return (target.name == link.name and target.parent.name == "skills"
            and target.parent.parent.parent == ROOT / "build"
            and bool(re.fullmatch("[0-9a-f]{16}", target.parent.parent.name)))


def link_skills(project, harness, *, remove=False, dry_run=False):
    project = project.resolve(strict=True)
    base = project / HARNESS[harness] / "skills"
    if base.resolve() != base:
        raise ValueError(f"Refusing a redirected skills directory: {base}")
    if remove:
        links = [p for p in base.glob("*") if owned(p)]
        if not dry_run:
            for link in links:
                link.unlink()
        return len(links)

    bundle = build()
    targets = {base / p.parent.name: p.parent for p in bundle.glob("skills/*/SKILL.md")}
    conflicts = [p.name for p, target in targets.items()
                 if (p.exists() or p.is_symlink()) and
                 not (p.is_symlink() and p.readlink() == target)]
    if conflicts:
        raise ValueError("No links created. Conflicting skills in "
                         f"{base}: {', '.join(sorted(conflicts))}")
    pending = [p for p in targets if not p.is_symlink()]
    if not dry_run:
        base.mkdir(parents=True, exist_ok=True)
        created = []
        try:
            for link in pending:
                link.symlink_to(targets[link], target_is_directory=True)
                created.append(link)
        except OSError:
            for link in created:
                if link.is_symlink() and link.readlink() == targets[link]:
                    link.unlink()
            raise
    return len(pending)


def updates():
    for name, pin in sources().items():
        output = subprocess.check_output(
            ["git", "ls-remote", "--exit-code", pin["repository"], "HEAD"],
            text=True, timeout=45,
        )
        head = output.split()[0]
        status = "unchanged" if head == pin["commit"] else f"review {pin['commit'][:12]} -> {head[:12]}"
        print(f"{name} repository HEAD: {status}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Verify both pins and prepare the skill bundle offline")
    commands.add_parser("updates", help="Compare repository heads without changing pins")
    for name in ("install", "uninstall"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--project", type=Path, required=True)
        cmd.add_argument("--harness", choices=HARNESS, required=True)
        cmd.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.command == "updates":
        updates()
    elif args.command == "build":
        bundle = build()
        print(f"{len(list(bundle.glob('skills/*/SKILL.md')))} skills in {bundle}")
    else:
        count = link_skills(args.project, args.harness, remove=args.command == "uninstall",
                            dry_run=args.dry_run)
        verb = "remove" if args.command == "uninstall" else "create"
        action = f"Would {verb}" if args.dry_run else verb.capitalize() + "d"
        print(f"{action} {count} links for {args.harness}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
