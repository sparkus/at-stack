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

## Parallel dispatch

Run `python3 -m unittest discover -s tests -p test_dispatch.py -v` for repeatable checks with simulated capacity. Run `python3 stack.py build` and use the returned directory for the separate live trial. Obtain permission to dispatch read-only workers. Use the current T3 catalog with the bundle's `models.py --auto`. Run `python3 dispatch.py` with the example in [Parallel work](adapters/t3.md#parallel-work) adapted to the following jobs and available routes.

1. Have a T3 worker simulate twelve independent tasks eligible for both routes. With three native and two T3 slots free, expect five launches and seven queued. Mark the five running. Complete one and confirm the planner refills only the freed slot. Repeat with no native slots and unknown T3 capacity. Confirm one request per acceptance and no duplicate assignments.
2. As soon as the first request is accepted and the host permits, have a second worker check that a running writer blocks a competing reader and writer while unrelated work proceeds. Fail a producer, replace it, then complete it. Confirm that only completion releases its independent verifier.
3. Give a fresh agent both checks to reproduce against the final bundle. Confirm that a running verifier with a failed producer is rejected. Record which calls actually ran and distinguish planner inputs from measured host limits.

On 2026-12-18 two T3 Opus workers ran the first two checks. The second found an inconsistent running verifier that the planner accepted. After the fix, an independent native agent reproduced both checks and verified the rejection. The twelve jobs were simulated. The trial did not exhaust a provider's live quota.
