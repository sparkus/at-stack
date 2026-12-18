# @stack

**An opinionated stack for building on T3 Code.**

@stack brings [Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/main/pstack) and [Theo Browne’s tstack](https://github.com/t3dotgg/tstack) into a single project. Pick a skill by name. Keep the author’s method and use T3 Code to run it.

This is an independent, early preview. The build and project links have automated tests. Live agent behavior across providers still needs validation.

## Try it

Use a Mac or Linux machine with Git and Python 3.9 or newer. The build runs offline after cloning. No package installation or API key is needed for the build.

```sh
git clone https://github.com/sparkus/at-stack.git
cd at-stack
python3 stack.py build
python3 -m unittest discover -s tests -v
```

Try the skills in a disposable project before using them in an existing checkout.

```sh
project="$(mktemp -d)"
git init -q "$project"
python3 stack.py install --project "$project" --harness codex --dry-run
python3 stack.py install --project "$project" --harness codex
echo "$project"
```

Open the printed directory in T3 Code and start a fresh Codex thread. For Claude Code, use `--harness claude` and start a Claude thread. Select a skill in the picker or ask the agent to read its SKILL.md directly. If a global skill has the same name, check which path the agent loaded.

For a first read-only check, try this prompt.

> Read .agents/skills/poteto-mode/SKILL.md and its T3 adapter. Which playbook would you choose to investigate a bug? Explain how you would verify the fix. Stop before making changes or starting agents.

For Claude Code, replace `.agents` with `.claude`. To remove the links, run this from the @stack checkout with the same project and harness.

```sh
python3 stack.py uninstall --project "$project" --harness codex
```

The installer links all 70 skills into the selected project. It refuses conflicting paths before creating links. Keep the @stack checkout in place. Links are machine-specific, so keep them out of your project’s commits. To upgrade, build and test, then uninstall and reinstall the project links from the same checkout. Uninstall preserves unrelated skills.

## Pick a starting point

| Goal | Skill |
| --- | --- |
| Reproduce a bug and verify the fix on the original surface | [poteto-mode](upstream/pstack/skills/poteto-mode/SKILL.md) |
| Understand a code path | [how](upstream/pstack/skills/how/SKILL.md) |
| Check what a change could break | [blast-radius](upstream/pstack/skills/blast-radius/SKILL.md) |
| Finish existing work while preserving authorship | [takeover](upstream/tstack/skills/takeover/SKILL.md) |
| Get an independent review from three providers | [council](upstream/tstack/skills/council/SKILL.md) |
| Prepare a PR for human merge | [full-stop](upstream/tstack/skills/full-stop/SKILL.md) |
| Take a change through merge | [full-send](upstream/tstack/skills/full-send/SKILL.md) |

Read the [pstack guide](upstream/pstack/docs/guide/README.md) and [tstack catalog](upstream/tstack/README.md) for the full workflows. Actual execution depends on the provider, repository access and available T3 tools.

**Review the triggers before installing.** Theo’s [catch-up](upstream/tstack/skills/catch-up/SKILL.md) can treat “catch me up” as permission to close issues or PRs and clean up work. Full-stop can trigger on conversational emphasis and can push branch changes. Full-send includes merging. Host permissions and explicit user limits still apply.

## What @stack changes

- **pstack** ships 60 skills, 22 playbooks and two agent personas. The build inserts a pointer to the [T3 adapter](adapters/t3.md) into each skill. Every playbook stays intact. This follows the pattern in [Lauren’s harness generator](https://github.com/cursor/plugins/blob/6ddd43568b1b1629fa4a51a7e834324e8fae88eb/scripts/generate-pstack-harness-trees.mjs).
- **tstack** ships all 10 skill directories byte-for-byte, including scripts and metadata.
- **T3 Code** supplies live tools for delegation, worktrees, history, verification and pull requests. The adapter is guidance for the agent. It cannot enforce permissions, supply missing models or run Cursor-only automations.

The first principle is to trust upstream. Document any behavioral departure with the source instruction, the platform limitation or evidence, and a test that shows when the workaround can be removed.

## Maintenance

[The source manifest](sources.json) records exact upstream commits and Git tree IDs. The T3 revision is a comparison point for reviewing platform changes. Run `python3 stack.py updates` to check all three repository heads without replacing any files. A change to cursor/plugins can be outside pstack. See [the maintenance guide](CONTRIBUTING.md) before updating a pin.

## License and credits

@stack is [MIT licensed](LICENSE). The original authors retain their copyrights. See [Lauren Tan’s license](upstream/pstack/LICENSE) and [Theo Browne’s license](upstream/tstack/LICENSE). This community project is independent of the upstream authors and T3 Code.
