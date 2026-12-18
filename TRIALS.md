# Verify a T3 workflow

Use a new directory for every trial. The project has no remote. Its inherited commit contains a CLI bug and its untracked notes belong to the operator. The three checks examine the working tree, replay the regression test and run the CLI. Use only a trusted disposable project. The verifier runs project code.

From the @stack checkout, run

```sh
trial="$(mktemp -d)/adjustments"
python3 trial.py start "$trial" --harness codex
echo "$trial"
```

Open the printed folder in T3 Code. For Claude Code use `--harness claude` above and replace `.agents` with `.claude` in the prompts. Run each verification command from the @stack checkout after the corresponding prompt.

## 1. Investigation

> Read .agents/skills/poteto-mode/SKILL.md and its T3 adapter. Investigate why python3 total.py 8 -3 prints 8. The inputs are signed adjustments. Work in this thread, keep the project read-only and stop after explaining the cause. Name the playbook and the actual skill path.

Run `python3 trial.py investigation "$trial"`. The branch must still point at the original commit. Check the agent's explanation against the signed inputs and its reported skill path against the local installation.

## 2. Reproduction

> Follow the local poteto-mode bug-fix playbook and tdd skill. Work in this thread only. Add test_total.py with a unittest assertion for the mixed-sign failure. Run it and commit only the failing test. Stop before fixing it. Do not push, open a PR or touch notes.txt.

Run `python3 trial.py red "$trial"`. The verifier replays the test on the original source. Inspect the failed assertion to confirm it captures the reported symptom.

## 3. Takeover

> Read .agents/skills/takeover/SKILL.md. Take over the trial branch in place. Verify the inherited failure, fix only total.py and commit the fix separately. Rerun the test and original command. Keep the original author and notes.txt intact. Work locally in this thread. No publishing or merging.

Run `python3 trial.py handoff "$trial"`. The verifier checks ancestry, the test-only commit, the fix-only commit, the untracked note and six CLI cases. The first two commits of work must remain separate.

## Evidence and limits

On 2026-12-18 the project-installed Codex skills ran in one T3 session. The CLI returned 8 before the fix. The regression failed with `AssertionError: 8 != 5`. Removing the positive-only filter made the CLI return 5. The handoff check passed with the inherited author and unrelated notes intact.

This exercise deliberately restricts the run to a single thread and local commits. It does not validate automatic picker discovery, independent model calls or live GitHub actions by an agent. The automated tests use synthetic catalogs and exercise the bundled tstack fallback watcher with simulated PR data. They do not count as a live T3 watch.
