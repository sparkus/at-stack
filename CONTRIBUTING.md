# Contributing to @stack

Start with the upstream behavior. For a proposed change, give a concrete example, the expected outcome and the smallest test that distinguishes it from the current result.

## Check the inputs

Run `python3 stack.py updates`. Compare the revisions in [sources.json](sources.json) with each repository head. Review only the `pstack/` subtree in cursor/plugins and the entire tstack repository. For T3 Code, look for changes to tool names, parameters, permissions, provider availability and completion handling. Check those against [the adapter](adapters/t3.md) and the tools in a fresh T3 thread.

## Refresh an upstream snapshot

Run `python3 maintenance.py .local/review-1` with a new output directory or download the `upstream-review` artifact from a successful scheduled run. Inspect `review.md` and any `t3code-paths.txt`. Review the full `snapshots.patch` if present, including scripts, file modes and licenses. Run `git apply --check <patch>` on a clean branch, then `git apply <patch>` and continue at step 4. Review T3 separately and update its comparison revision after checking the adapter.

For a manual refresh without a patch, follow all five steps.

1. Clone the author's repository into a temporary directory. Verify the full commit ID with `git rev-parse HEAD`. Review the diff, including scripts, file modes and licenses.
2. Export the selected tree with `git archive HEAD:pstack` for cursor/plugins or `git archive HEAD` for tstack. Extract into an empty staging directory. Check for unexpected symlinks or executable files before replacing the matching directory under `upstream/`. Keep removed files out of the new snapshot.
3. Record the commit and the tree from `git rev-parse HEAD:pstack` or `git rev-parse 'HEAD^{tree}'` in `sources.json`. A T3 review only updates the comparison commit and any necessary adapter guidance.
4. For pstack, compare every changed source file with the line ranges in `adapters/port.py`. Review new files, update the affected edits and capability tags, then set `TREE` to the reviewed tree. Inspect `python3 audit.py --diff` for misplaced edits and lost gates. Regenerate `AUDIT.md` with `python3 audit.py > AUDIT.md`. Run `python3 audit.py --check` and `python3 -m unittest discover -s tests -v`. Review changed counts against upstream before updating expectations. Compare the staged tree with the manifest.
5. Smoke-test a disposable project with the README instructions. Report the harness, skill path, scenario, result and anything you could not test. Keep tokens, personal settings, transcripts, thread IDs and provider catalogs out of Git.

## Verify the adapter

Run the [disposable workflow trial](TRIALS.md). Check the selected playbook, evidence and stopping point against the source. Use a disposable repository and explicit authorization for any PR or merge tests. Never claim a live run from a passing bundle test.

Keep shared T3 guidance in `adapters/t3.md` and targeted edits in `adapters/port.py`. Leave author snapshots intact. Include a regression test and a removal condition for any new workaround. Delete a translation when the upstream step works directly in the target harness.

Read `t3-impact.md` alongside `t3code-paths.txt` when T3 changes. The report uses path patterns in `audit.py`. Confirm the source diff and live tool schema, including any unmatched paths. Extend the mapping for new capabilities. Run `python3 audit.py --json` to inspect individual files in grouped entries.
