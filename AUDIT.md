# pstack on T3 Code

Reviewed 643 files in pstack tree `defc4895e1ba72b7192d051a9560ee9d0c6ad363`. Run `python3 audit.py --json` for every path or `python3 audit.py --diff` to inspect the exact edits before the shared skill pointer.

Unchanged preserves the upstream body. Translated replaces host commands, paths or persona loading. Optimized uses a T3 capability to change how a step runs. Every skill includes the shared T3 pointer. Capabilities include steps handled by that pointer alone. The source snapshots stay intact.

The original watcher is bundled for reference. T3 owns PR waits. The original guide describes the source harness. Benny and plugin packaging stay outside the bundle. The generated worktree launcher calls a read-only Python helper. The agent checks PRs and thread ownership separately.

## Skill (60)

| File | Decision | T3 capabilities |
| --- | --- | --- |
| `architect` | Unchanged | Portable |
| `arena` | Optimized | agents, models, worktrees |
| `automate-me` | Optimized | skills, history, agents |
| `benchmark-checklist` | Unchanged | Portable |
| `blast-radius` | Unchanged | pr |
| `bro` | Unchanged | Portable |
| `correct` | Unchanged | Portable |
| `create-formal-verification-skill` | Unchanged | skills |
| `create-verification-skill` | Translated | skills, surface |
| `figure-it-out` | Unchanged | agents, models, worktrees |
| `how` | Translated | agents |
| `in-your-own-words` | Unchanged | Portable |
| `interrogate` | Optimized | agents, models, worktrees |
| `ketchup` | Optimized | models, visuals, history |
| `ketchup-video` | Unchanged | visuals |
| `maintain-formal-verification-skill` | Unchanged | skills |
| `maintain-verification-skill` | Translated | skills, surface |
| `make-bot-ui` | Optimized | schedules, secrets |
| `no-comments` | Translated | agents |
| `no-prose` | Translated | skills, history |
| `poteto-help` | Translated | skills, models, schedules, agents, pr, worktrees |
| `poteto-mode` | Optimized | agents, models, pr, surface, skills |
| `principle-attack-the-premise` | Unchanged | Portable |
| `principle-boundary-discipline` | Unchanged | Portable |
| `principle-build-the-lever` | Unchanged | Portable |
| `principle-encode-lessons-in-structure` | Unchanged | Portable |
| `principle-exhaust-the-design-space` | Unchanged | Portable |
| `principle-experience-first` | Unchanged | Portable |
| `principle-explain-the-number` | Unchanged | Portable |
| `principle-fix-root-causes` | Unchanged | Portable |
| `principle-foundational-thinking` | Unchanged | Portable |
| `principle-guard-the-context-window` | Unchanged | agents |
| `principle-laziness-protocol` | Unchanged | Portable |
| `principle-make-operations-idempotent` | Unchanged | Portable |
| `principle-migrate-callers-then-delete-legacy-apis` | Unchanged | Portable |
| `principle-minimize-reader-load` | Unchanged | Portable |
| `principle-model-the-domain` | Unchanged | Portable |
| `principle-never-block-on-the-human` | Unchanged | Portable |
| `principle-outcome-oriented-execution` | Unchanged | Portable |
| `principle-prove-it-works` | Unchanged | Portable |
| `principle-redesign-from-first-principles` | Unchanged | Portable |
| `principle-separate-before-serializing-shared-state` | Unchanged | worktrees |
| `principle-sequence-verifiable-units` | Unchanged | Portable |
| `principle-subtract-before-you-add` | Unchanged | Portable |
| `principle-test-behavior-not-implementation` | Unchanged | Portable |
| `principle-type-system-discipline` | Unchanged | Portable |
| `recall` | Optimized | history, pr, agents |
| `reflect` | Translated | history, skills |
| `reframe` | Unchanged | Portable |
| `setup-pstack` | Optimized | models, skills |
| `sharpen` | Unchanged | Portable |
| `show-me-your-work` | Optimized | history, agents, models, visuals |
| `statechart` | Unchanged | Portable |
| `swarm` | Optimized | agents, models, worktrees |
| `tdd` | Unchanged | surface |
| `teach` | Unchanged | Portable |
| `technical-writing` | Unchanged | Portable |
| `typescript-best-practices` | Unchanged | Portable |
| `unslop` | Unchanged | Portable |
| `why` | Unchanged | pr |

## Playbook (22)

| File | Decision | T3 capabilities |
| --- | --- | --- |
| `authoring-a-skill` | Translated | skills |
| `autonomous-run` | Optimized | models, schedules, pr |
| `autopilot-full` | Optimized | agents, models, worktrees, pr, ci, surface, schedules |
| `autopilot-stack` | Optimized | agents, models, pr, schedules |
| `babysit` | Optimized | pr, ci |
| `bug-fix` | Translated | models, agents, surface |
| `eval` | Optimized | agents, models, history |
| `feature` | Translated | models, agents, surface |
| `hillclimb` | Translated | models, agents, surface |
| `investigation` | Unchanged | Portable |
| `multi-phase-plan` | Unchanged | pr, surface |
| `opening-a-pr` | Optimized | pr, worktrees |
| `pause-safely` | Optimized | agents, schedules, pr |
| `perf-issue` | Translated | models, agents, surface |
| `prototype` | Optimized | models, surface, visuals |
| `refactoring` | Translated | models, agents, surface |
| `runtime-forensics` | Translated | surface, agents |
| `session-pickup` | Optimized | history |
| `shipping` | Optimized | pr, ci, agents, worktrees, surface |
| `trace-forensics` | Unchanged | agents, models |
| `visual-parity` | Translated | models, surface, worktrees |
| `worktree-cleanup` | Optimized | worktrees, history, pr |

## Persona (2)

| File | Decision | T3 capabilities |
| --- | --- | --- |
| `comment-sicko` | Unchanged | agents |
| `poteto-agent` | Translated | agents, models |

## Support (11)

| File | Decision | T3 capabilities |
| --- | --- | --- |
| `skills/create-verification-skill/references/feature-map-example/README.md` | Unchanged | Portable |
| `skills/create-verification-skill/references/feature-map-example/create-note.md` | Unchanged | Portable |
| `skills/create-verification-skill/references/feature-map-example/search.md` | Unchanged | Portable |
| `skills/poteto-help/references/prompting.md` | Translated | schedules |
| `skills/poteto-help/references/recipes.md` | Translated | schedules |
| `skills/poteto-mode/references/bugbot-triage.md` | Unchanged | Portable |
| `skills/poteto-mode/scripts/worktree-audit.sh` | Optimized | worktrees |
| `skills/poteto-mode/worker.md` | Unchanged | Portable |
| `skills/show-me-your-work/references/decision-log-template.tsv` | Unchanged | Portable |
| `skills/show-me-your-work/scripts/log.sh` | Unchanged | Portable |
| `skills/typescript-best-practices/references/patterns.md` | Unchanged | Portable |

## Other files

| Group | Count | Decision |
| --- | --- | --- |
| Benny automation | 12 | Excluded |
| Original watcher and Bun support | 15 | Reference |
| Plugin packaging | 3 | Excluded |
| Statechart tools and fixtures | 497 | Unchanged |
| Upstream reference and license | 21 | Reference |
