# Insight Gaps redesign — execution contract

## Operator instructions (current authority)
- Recovery routine explicitly requested: if execution stops, retry after a pause. Use a 30-minute scheduler, persistent checkpoints and one active writer; pause on owner/security/approval blockers, stop when verified complete. Applies only to this website rebuild, not other projects.
- Additional scope: prepare the reports afresh and make all public report narratives scrollytelling, using existing evidence and with accessible static fallback. Detailed contract: REPORT_SCHEMA.md; implementation authority: ../../MASTER_PLAN.md.
- Inspect the full website at the Desktop/insightgaps/insightgaps.github.io checkout.
- Make a professional, creative, comprehensive redesign plan and implement the rebuild.
- Conduct deep research into website making before design decisions.
- Collect useful skills from other Git repositories, review their sources and apply relevant guidance.
- On transient errors, pause and retry; checkpoint progress rather than abandon the task.

## Scope and retained boundaries
The current explicit redesign authorization replaces old presentation-only restrictions on design tokens and layout. It does not authorize publishing, DNS/hosting changes, deleting investigations, inventing reporting, changing evidence, submitting client-portal actions, or exposing confidential client data. Deployment lock remains active. Investigation and commercial analysis tracks remain distinct. Source/correction/trust records remain intact. No push or production commit is part of this run.

## Single-writer ownership
- Parent: Desktop checkout, integration and design; no edits to the AnikOS checkout.
- Research agents: exclusive files under docs/redesign/research/ only, assigned individually.
- Implementation agents: exclusive file sets assigned after research; never build concurrently into one output directory.
- No evidence of a competing process working in this Desktop checkout in initial process/CWD and git-worktree inspection. Preserve and hash all original local edits before code changes.

## Acceptance
1. Complete machine-counted route inventory and source/build audit with exclusions explicitly listed.
2. Cited primary-source research with implementable decisions and rejected ideas.
3. Reviewed useful external skills; source/revision/license and application ledger.
4. One authoritative MASTER_PLAN.md, DESIGN.md and route coverage ledger.
5. Working local site covering public editorial, investigation, trust, contact, search, analysis-entry and learning-entry experiences; protected client app/data excluded from rewriting and verified unchanged.
6. No route deletion, invented evidence or fake submission success.
7. Repeatable build plus link, data-integrity, responsive, keyboard, reduced-motion and browser checks, with actual results recorded.
8. Local preview and short verified handoff; open gaps named plainly.

## Tracker
| Step | State | Evidence | Blocker |
|---|---|---|---|
| Inventory and baseline preservation | in progress | Initial git/process/source discovery | Legacy build references missing content/ and config/ |
| Deep external research | in progress | research/ deliverables | none |
| External skill review/install | in progress | catalog discovery | installation pending review |
| Master plan and design system | pending | MASTER_PLAN.md, DESIGN.md | audit/research |
| Implementation | pending | change ledger | design decision |
| QA and repair | pending | verification reports | implementation |
| Local delivery | pending | preview URL, final report | QA |

## Decisions
- Rebuild locally and review before publication.
- Prefer the simplest reproducible static architecture compatible with existing GitHub Pages hosting over adding a framework for appearance alone.
- Adopt patterns from reference newsrooms; do not copy their reporting, identity, or proprietary assets.
- Treat “best in the field” as a quality ambition, not an objectively provable claim.
