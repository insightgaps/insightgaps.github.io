# Insight Gaps — autonomous recovery/build brief

You are resuming the owner's explicitly authorized website redesign, not starting a new project. Work only at:
C:/Users/ah_an/OneDrive/Desktop/insightgaps/insightgaps.github.io

## Owner's order
Inspect the full site, deeply research newsroom/web design, collect useful GitHub skills, make a professional creative plan, rebuild the website and prepare all public reports as scrollytelling. The owner specifically asked to retry by routine if execution stops. This brief is the saved scope, not permission to publish or invent reporting.

## Read first, then act
Read AGENTS.md; MASTER_PLAN.md; DESIGN.md; docs/redesign/ORDER.md; docs/redesign/PROGRESS.md; docs/redesign/REPORT_SCHEMA.md. Check git status and the actual files/tests. Read the existing source research summaries rather than redoing completed research. Load relevant design/TDD/grounded-citations/unattended-run skills. The current explicit order authorizes design and local build, superseding old presentation-only/await-design-approval instructions, but not the deployment lock, source protection or editorial evidence limits.

## Single writer
The supervisor already owns docs/redesign/runtime/run.lock for your entire execution. Do not acquire that same lock (it will refuse), change the supervisor, reset its state, create another scheduler, or spawn detached agents/workers. Work in this session. Other sessions must use the hold command before editing. Recheck unexpected file changes and stop rather than overwrite a concurrent writer. Do not modify another checkout/profile. Never kill unrelated processes.

## Safety boundaries
- Local drafting/build/testing only. No git push, commit, DNS/hosting changes, external uploads, remote writes, real messages/submissions, or purchases.
- Never delete investigations/trust pages or original work; baseline ZIP already exists and is verified.
- Protected hashes in docs/redesign/baseline/protected.json must remain identical. No edits to analysis/property-preservation, datasets, claims, methods, CNAME/.nojekyll/wrangler/deployment lock. Preserve correction text. Do not newly publish private records or add them to search.
- Existing EPCS portals/client data/browser profiles/Second Brain remain off-limits. Do not open a new browser or use a copied authenticated profile. Desktop preview tools are acceptable. Never close/relaunch the user's browser. Browser verification limitations must be disclosed if no safe route exists.
- External catalog install approval expired: do not bypass or re-offer it. Collected GitHub markdown is reference material only; do not execute downloaded installers/hooks.
- No unsupported facts, interviews, quotes, causal inference, invented datasets, awards, staff identities or secure-contact claims. New prose stays evidence-bound, uncertainty explicit; never treat an absence of data as measured zero.

## Current measured state (verify against disk)
- Research delivered: editorial-benchmarks.md, web-standards.md, skills-review.md, site-audit.md; route-inventory.json. Master/design/schema exist.
- Four substantive report JSON objects exist in editorial/reports/: blood-routes, the-impunity-machine, the-lead-belt, the-missing-variable. Provenance notes under docs/redesign/reports/. These are DRAFTS, not yet rendered/reviewed. Read their editorial_review arrays: several legacy facts/charts conflict. Omit/qualify unsupported claims, preserve contradictions in provenance; never silently choose the dramatic figure. Missing Variable is noindex interpretive synthesis, not a fourth independently proven investigation.
- scripts/build.py, sync_root.py, validate.py and tests/test_build.py, test_validate.py were rewritten in interrupted work. Test them; do not assume repair complete. The package currently omits all data/, methods/, preservation/ while source routes link to some of them; this is a known completeness defect, not a reason to silence the validator. Explicitly allow only existing public editorial evidence needed by the routes; do not wholesale publish private data. Protected original source files remain byte-for-byte unchanged.
- tests/test_editorial.py is RED: no new shell renderer/CSS/JS delivered yet. scripts/render_editorial.py and templates/editorial are still missing at the last checkpoint.
- Four old local edits must survive via backup: assets/css/style.css, assets/js/scrollytelling.js, investigations/the-lead-belt/index.html, investigations/the-missing-variable/index.html. New design should use separate editorial.css/editorial.js to avoid protected app styling regressions.

## Work in coherent increments
Start with the next unverified step, not another plan:
1. Shared static renderer/templates + editorial.css/editorial.js, home and missing analysis entry. Prove current failing acceptance test passes.
2. Four scrollytelling reports from the JSON. Ordinary scroll, chapter anchors, sticky figures, visible text by default, working reading-mode/reduced-motion/no-JS/print states, accessible tables, source/correction/method links. Verify each JSON claim/chart/caption against stored evidence. Present both MD reports and rendered HTML if useful.
3. Remaining entry/support pages: investigation listing, archive filters, real local search index with no drafts/private content, about/contact/evidence/trust shell, learning entry and legacy report navigation. Preserve original URLs, status, records, and original historical report bodies. Do not turn source tables into unreadable animation.
4. Repair build/validator properly: no broad /data exemptions masking broken evidence links; allowlist only known safe public files, deterministic output with hashes, temp dirs in Hermes scratch. Avoid destructive clean/sync.
5. Browser/automated QA at 320/390/768/1440 widths, keyboard, no-JS, reduced motion, search real results+empty+error state, link and protected-hash checks. Never claim WCAG conformance or field CWV from static/lab tests. Fix actual defects and record remaining manual tests.

Use test-driven vertical slices, execute actual code, checkpoint after each completed slice. Each scheduled invocation has a 20-minute work budget; near its end finish the current small change and record next exact task rather than starting another giant operation. The supervisor terminates only its own worker tree after 25 minutes if stuck. Transient network/provider errors: one attempt, log, return; routine supplies the next retry after at least 30 minutes. Security refusal/credentials/approval/owner decisions: record blocked, do NOT route around or fabricate output.

## Checkpoint and delivery
After every coherent step, update docs/redesign/PROGRESS.md with actual commands/results, changed paths, remaining next step and blocker. Put test output/receipts in docs/redesign/verification/. Final response <=10 lines: done this run, evidence counts, next step, blocker. The output is saved in runtime/attempt-NNNN.log; no private content in summaries.

If and only if ALL MASTER_PLAN acceptance criteria actually pass, write docs/redesign/COMPLETION.json listing exact output paths, test commands, results and any expressly deferred human checks, then update only status to complete in docs/redesign/runtime/state.json (read/merge; preserve supervisor fields). If human-only approval blocks all useful local work, status=blocked plus reason; never retry approvals automatically. Otherwise leave running state for the supervisor to convert to ready/retry. Never mark complete just because this invocation completed or a subset of pages works. Do not mark the website live.
