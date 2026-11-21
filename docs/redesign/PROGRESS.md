# Progress checkpoint

## Current handoff — integrated local gates pass; owner review pending

The recovery supervisor failed its last model start with `invalid_params`; do not interpret that attempt as a site build. The delegated route/search/packaging artifacts were integrated in the Desktop checkout. This interactive session acquired the required 45-minute single-writer hold; status read-back showed `worker_alive: false` and `eligibility: interactive-hold`. The hold must be released when handing work back.

### Verified in this session
- Full `python -m unittest discover -s tests -v`: **137 tests, 0 failures, 1 platform-permission skip** (real symlink creation); symlink guard logic has a separate passing test.
- Focused editorial/search/support tests: **44 passed**; search-only rerun: **19 passed**.
- Search index: `search-index.json`, **19 records** from 21 allowed page files; `/learn/` included; two noindex pages skipped. Four exact unavailable master-workbook filenames are redacted in index text while the public missing-dataset caveat and `osm_schools.geojson` methodology prose remain searchable.
- Support renderer: 25 outputs regenerated and `--verify` passes. The zero-H1 Lead Belt legacy route gets a shell-supplied heading; its historical body remains snapshotted and unchanged.
- Sitemap: 44 URLs; `/learn/` included and the four noindex routes excluded.
- Staging build to Hermes scratch: **338 files**, exit 0; 191 protected files hash-matched by the build baseline. Validator: **0 errors, 5 warnings** (4 index-page OG images absent; 1 CSV row has an extra unquoted comma).
- Independent protected-baseline check: **209/209 tracked files match**, none missing.
- Browser smoke test at `http://127.0.0.1:4176/`: home, report, search, and learning routes render; “Blood Routes” gives 11 results, nonsense query 0, no console errors; keyboard tab sequence reaches search controls/nav; no-JS browse section and report text remain present; reduced-motion media query is honored. Correct viewport check at 320/390/768/1440 CSS px found no document-level horizontal overflow; wide tables remain inside horizontally scrollable containers.

### Open before publication
- Owner/editorial review of all four report drafts and generated narrative/illustrations.
- Consider adding OG images to `/analysis/`, `/archive/`, `/investigations/`, `/search/`; decide whether to repair the malformed BD-INV-001 CSV notes field (currently warning-only).
- No commit, push, production build, or deployment was performed.

Updated receipts: `verification/build-checks.json`, `verification/search-checks.json`, `verification/support-checks.json`. The project remains **active**, not complete, pending owner review and the remaining acceptance steps.

### Recovery configuration
- Job: `abc2686ba19b` — Insight Gaps redesign — checkpoint recovery.
- Every 30 minutes, catch-up once after downtime; job creation and list read-back verified, gateway running.
- Scheduler entry: `C:/Users/ah_an/AppData/Local/hermes/scripts/insightgaps_redesign_resume.py` (minimal runtime hook; all project code under this repository).
- Supervisor: `docs/redesign/tools/resume_watchdog.py`; brief: `docs/redesign/RESUME_BRIEF.md`; state/logs: `docs/redesign/runtime/`.
- 14 safety tests pass, including real subprocess execution, failed-worker retry, exclusive-lock refusal and live-PID restart refusal. Runtime entry correctly stayed silent under interactive hold.
- At least 30-minute cooldown after a worker returns; no busy-loop provider probes. Owner pause, blocked approval and completion stop further work. Normal approvals are retained. No detached child agents.
- Worker work budget 20 minutes, own-tree hard ceiling 25 minutes. Installed scheduler's script timeout verified 3600 seconds, inactivity timeout 600 seconds. Machine and gateway must remain running; no power-on guarantee.
- First full scheduled model execution is pending initial dispatch. A successful schedule does not prove the website finished.
- No git push/commit, deployment/DNS changes, protected-data edits or catalog-approval bypass.

### Single writer
Interactive sessions must acquire a hold before edits: `python docs/redesign/tools/resume_watchdog.py hold --minutes 45`. A live worker causes refusal. Release the hold only when handing back: `python docs/redesign/tools/resume_watchdog.py release`. Scheduled workers already hold the OS lock; do not reacquire it. Do not edit during their active execution.

## Earlier baseline checkpoint (historical; next-step notes superseded above)

## Verified
- Desktop checkout HEAD: db6aeba3ba53527d11447c6f038d2a0d0f9fc2bb.
- Original working tree preserved: 464 files, ZIP entries individually SHA-256 checked.
- Backup: ../_redesign_backup_20261117_035837/working-tree.zip.
- SHA-256: bab61389ead9a90e9f52bbd76df7d5a3775a4ba593495ef867f247bf4de6f37e.
- 209 protected file hashes recorded in baseline/protected.json.
- Existing 4 modified tracked files and 12 scratch scripts remain preserved.
- Local current-site preview responds HTTP 200 at http://127.0.0.1:4174/.
- Existing build executed and failed: missing content/pages/pages.json. content/ and config/ absent; not a transient network failure, so repair required rather than retrying unchanged.
- No production edits, push, deployment or DNS changes.

## Active research ownership
| Owner | Exclusive output |
|---|---|
| sa-0-6c023841 | research/editorial-benchmarks.md, editorial-sources/ |
| sa-1-03ccdaa4 | research/web-standards.md, standards-sources/ |
| sa-2-d060b125 | research/site-audit.md, route-inventory.json, audit-tools/ |
| sa-3-50136c96 | research/skills-review.md, skill-sources/ |

## Skills
Catalog install approval expired for Impeccable and addyosmani accessibility. Neither is installed; no approval bypass. Read-only public GitHub skill collection/review proceeds as project research. Existing design/TDD/research skills loaded.

## Next gate
Verify research outputs, reconcile observed website against stale governance/build documents, write one MASTER_PLAN and design specification, then implement test-first. Never restart the old build or run sync_root --clean until its source/output behavior is repaired and tested. Do not claim the rebuild complete while research or route coverage is incomplete.
