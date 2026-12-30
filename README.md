# @stack

**An opinionated stack for building on T3 Code.**

@stack brings [Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/main/pstack) and [Theo Browne’s tstack](https://github.com/t3dotgg/tstack) into a single project. Pick a skill by name. Keep the author’s method and use T3 Code to run it.

This is an independent preview. A single-thread T3 trial verified a read-only investigation, a failing regression test and a local takeover in Codex. Cross-provider execution and live PR delivery still need validation. [Repeat the trial](TRIALS.md) to check your own installation.

## Try it

Use a Mac or Linux machine with Git and Python 3.9 or newer. The build runs offline after cloning. No package installation or API key is needed for the build.

```sh
git clone https://github.com/sparkus/at-stack.git
cd at-stack
python3 stack.py build
python3 audit.py --check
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

- **pstack** ships 60 skills, 22 playbooks and two agent personas. Every skill points to the [T3 adapter](adapters/t3.md). The [build rules](adapters/port.py) translate host-specific steps in the generated bundle. The [audit](AUDIT.md) records each decision. Run `python3 audit.py --diff` to inspect the edits.
- **tstack** ships all 10 skill directories byte-for-byte, including scripts and metadata.
- **T3 Code** supplies live tools for delegation, worktrees, history, verification and pull requests. The adapter is guidance for the agent. It cannot enforce permissions, supply missing models or run Cursor-only automations.

The first principle is to trust upstream. Document any behavioral departure with the source instruction, the platform limitation or evidence, and a test that shows when the workaround can be removed.

For example, pstack Babysit keeps Lauren’s conflict, review and CI order. The parent uses T3’s PR watch and wakes on events. Shipping still requires an independent verdict and checks the verified head before merging. A queued merge stays pending. If T3 cannot retarget a stacked PR, the run holds at that layer. Theo’s `babysit-pr` remains a separate choice.

Recall reads scoped T3 history. Cleanup separates read-only Git evidence from thread ownership and PR checks. Unknown ownership and ignored files hold a tree for review. The webhook UI targets an authorized T3 scheduled task. A request specifically for Grok Bot still needs that integration. Benny remains outside the installation.

## Parallel work

@stack starts independent work as soon as its prerequisites clear and capacity permits. A feature can have one owner while another agent prepares an independent test suite. Two agents editing the same shared file take turns. A verifier waits for the artifact it must check. Arena and Interrogate keep their panel requirements. Council retains three reviewers and Sol Loop uses one at a time.

The [dispatch planner](adapters/dispatch.py) proposes the next assignments from the lead's [task and capacity snapshot](adapters/t3.md#parallel-work). The lead supplies eligible routes, names shared resources, issues the calls and checks their results. There is no fixed @stack worker ceiling. Native slots can fill first and T3 can accept eligible overflow. When T3 does not report free slots, the lead requests one admission at a time and can start the next request as soon as T3 accepts the previous one. A refusal pauses that route. Explicit serial execution and host limits always apply.

Run the example in the adapter with `python3 adapters/dispatch.py` from the checkout. The helper reads stdin and stores nothing. Retire it when T3 can schedule the same dependencies, resource conflicts and independent verification directly. Use the [dispatch trial](TRIALS.md#parallel-dispatch) to check equivalence.

## Automatic model selection

No setup file is required. The [T3 adapter](adapters/t3.md) tells the agent to pass T3’s current capability catalog to the [selector](adapters/models.py) before delegation. The selector combines Lauren’s nine roles with two @stack roles. These rankings express project preferences. Theo’s workflows retain their own model instructions.

| Work | Automatic preference order |
| --- | --- |
| Long-running orchestration | Orchestrator (Neon), Gemini Neon, Opus 5.6, Astra, Opus 5.5 Fast, standard Opus 5.5 |
| Coding, visualization, judgment and prose | Opus 5.6, Astra, Opus 5.5 Fast, standard Opus 5.5, Gemini Neon |
| Swarm workers and verification | Same order as coding, starting at high effort instead of xhigh |
| Arena and Interrogate | Fable, Opus 5.6 and Gemini Neon. Opus 5.5 Fast can cover the Opus seat. Astra can fill one seat when fewer than two remain. |
| Cross-judge | Opus 5.6, Opus 5.5 Fast, Gemini Neon, Astra. Require a known vendor different from the parent’s. |

The lead selection is a recommendation for starting or assigning work. The active chat keeps its model. The dedicated Neon orchestrator uses its native settings. The selector checks delegation permissions, model IDs and supported options. It reports skipped choices and ambiguous providers. Catalog availability alone cannot confirm that a request will run.

Ask T3 to use setup-pstack to inspect the plan. To inspect it directly, run `python3 adapters/models.py --auto` from the checkout or `python3 models.py --auto` from a built bundle with the JSON result of `orchestrator_capabilities` on stdin. Inspect `ready` and `blocked` separately. A missing judge leaves coding available. Use `--role 'arena runners'` instead of `--auto` to check a single role and get a nonzero exit on failure. Recompute with the next catalog. This command launches no agents and saves no assignments.

### Optional overrides

Use setup-pstack for guided customization or create a private `~/.config/at-stack/roles.json` file. For example, to inherit the active chat model for bug fixes and apply the medium budget to other slugs, use

```json
{"budget": "medium", "roles": {"bug-fix": ["inherit-parent"]}}
```

For an explicit provider, use a list of T3 targets with `providerInstanceId`, `model` and `options` copied from your live catalog. Those options are final. The budget adjusts only upstream-style slugs. Keep private settings outside the repository.

Omit a role to use automatic routing. The legacy aliases `auto` and `inherit-parent` both inherit the active selection and return an empty target. Explicit model choices never fall through to the automatic rankings. Check for omitted catalog entries before concluding a model is unavailable.

## Maintenance

[Review upstream changes](https://github.com/sparkus/at-stack/actions/workflows/upstream.yml) runs daily at 11:17 UTC and on manual dispatch. It compares the pinned skill trees, prepares a patch for changes and maps T3 paths to relevant checks. A successful main run with changes triggers a [read-only handoff](.github/workflows/handoff.yml). The handoff verifies the artifact and sends only the run ID to the configured T3 webhook. A failed or unchanged comparison never starts AI work.

In a separate checkout, T3 follows the [nightly review procedure](NIGHTLY.md). Neon coordinates and first analyzes whether a change genuinely belongs in `@stack` (defaulting `t3code` churn to `no-change` rather than duplicating host prompts, within word caps checked by `audit.py --check`). Opus 5.6 implements any needed edits, then Astra and Gemini Neon run separate independent read-only reviews and prompt-injection sign-offs on the exact validated tree. Only when both approve and `Verify @stack` passes does the job publish a human-first PR and squash-merge it into `main`; any missing or failed gate withholds merge (or leaves a draft PR). GitHub runs CI on the branch and PR. Deploying remains manual. The detection job works without T3 in forks. The webhook is scoped to this repository and stored in the Actions secret `AT_STACK_T3_WEBHOOK`.

GitHub hosts the public personal repository's workflows. For a Jog-enabled organization or eligible private repository, set the repository variable `AT_STACK_JOG=true` after installing Jog and verifying runner access. That routes pushes and upstream comparisons to Jog. Pull requests and the handoff stay on GitHub. Unset the variable to restore GitHub runners.

[The source manifest](sources.json) records exact upstream commits and Git tree IDs. The T3 revision is a comparison point for reviewing platform changes. Run `python3 stack.py updates` to check all three repository heads without replacing any files. A change to cursor/plugins can be outside pstack. See [the maintenance guide](CONTRIBUTING.md) before updating a pin.

## License and credits

@stack is [MIT licensed](LICENSE). The original authors retain their copyrights. See [Lauren Tan’s license](upstream/pstack/LICENSE) and [Theo Browne’s license](upstream/tstack/LICENSE). This community project is independent of the upstream authors and T3 Code.
