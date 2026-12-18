# Contributing to @stack

Start with the upstream behavior. For a proposed change, give a concrete example, the expected outcome and the smallest test that distinguishes it from the current result.

## Check the inputs

Run `python3 stack.py updates`. Compare the revisions in [sources.json](sources.json) with each repository head. Review only the `pstack/` subtree in cursor/plugins and the entire tstack repository. For T3 Code, look for changes to tool names, parameters, permissions, provider availability and completion handling. Check those against [the adapter](adapters/t3.md) and the tools in a fresh T3 thread.

## Refresh an upstream snapshot

1. Clone the author's repository into a temporary directory. Verify the full commit ID with `git rev-parse HEAD`. Review the diff, including scripts, file modes and licenses.
2. Export the selected tree with `git archive HEAD:pstack` for cursor/plugins or `git archive HEAD` for tstack. Extract into an empty staging directory. Check for unexpected symlinks or executable files before replacing the matching directory under `upstream/`. Keep removed files out of the new snapshot.
3. Record the commit and the tree from `git rev-parse HEAD:pstack` or `git rev-parse 'HEAD^{tree}'` in `sources.json`. A T3 review only updates the comparison commit and any necessary adapter guidance.
4. Run `python3 stack.py build` and `python3 -m unittest discover -s tests -v`. Review any changed skill or playbook counts against upstream before updating test expectations. Compare the staged snapshot tree from `git write-tree` and `git ls-tree` with the manifest.
5. Smoke-test a disposable project with the README instructions. Report the harness, skill path, scenario, result and anything you could not test. Keep tokens, personal settings, transcripts, thread IDs and provider catalogs out of Git.

## Verify the adapter

In a fresh T3 project, ask for a read-only investigation, a local bug fix with a failing reproduction, and a handoff to a named tstack skill. Check the selected playbook, evidence and stopping point against the source. Use a disposable repository and explicit authorization for any PR or merge tests. Never claim a live run from a passing bundle test.

Keep T3 translations in `adapters/t3.md`. Leave author snapshots intact. Include a regression test and a removal condition for any new workaround.
