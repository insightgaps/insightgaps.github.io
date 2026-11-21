# Blood Routes — scrollytelling report provenance note

Companion to `editorial/reports/blood-routes.json` (drafted 2026-11-17 for the redesign, not published).

## Scope and authority
- Owner authorization (MASTER_PLAN.md): rebuild reports as scrollytelling from existing evidence; **no new research assertions, no fresh verification of upstream primary sources, no publication**. Deployment lock, corrections permanence and investigation/analysis separation retained (AGENTS.md).
- This report is a reconstruction of BD-INV-001 from the published page, claim register, clean dataset, corrections log, evidence appendix and the three alternate drafts. It does not re-audit anything.

## Source map (chapter → claims/records)
| Chapter | Claims / records | Key files |
|---|---|---|
| the-rush | R-01 (Supported); C-002 | claims/BD-INV-001.json; data/BD-INV-001.csv; corrections/index.html |
| the-gap | R-02 (Supported) | claims/BD-INV-001.json; data/BD-INV-001.csv; evidence/index.html (definitional reconciliation) |
| the-file | R-06 (Confirmed) | claims/BD-INV-001.json; data/BD-INV-001.csv; evidence/index.html (sanitisation audit) |
| where-it-happens | R-06 (Confirmed) | claims/BD-INV-001.json; data/BD-INV-001.csv (hotspot rows); story pilot provenance note |
| the-night | R-07 (Confirmed); C-001 | claims/BD-INV-001.json; corrections/index.html; data/BD-INV-001.csv |
| the-contract | R-03 (Confirmed) | claims/BD-INV-001.json; data/BD-INV-001.csv |
| the-phoenix | R-04 (Contested) | claims/BD-INV-001.json; investigations/blood-routes/index.html (Phoenix scene) |
| the-voids | R-05 (Confirmed) | claims/BD-INV-001.json; evidence/index.html (published official record) |

## Editorial decisions
1. **Periods stated everywhere.** Eid-ul-Fitr 2026 = 15 days; Eid-ul-Adha 2024 = 14 days vs 2025 = 13 days — the unequal windows are stated in chapter, table and limitations, not hidden.
2. **Denominator mismatch surfaced.** The +19.08% Adha change compares unequal periods; C-002 corrected only the arithmetic (29% → 19.08%), not the window lengths. Flagged in `limitations` and `editorial_review`, and in the chapter-1 caption.
3. **Official count vs modelled estimate separated.** 5,480 (police FIR) and 31,578 (modelled 30-day) are presented as different definitions, never as two measurements of one quantity. The WHO/Bangladesh year alignment is not independently verified (both figures carried "as published in the live report"); this is stated in the chapter, table, limitations and editorial_review — no year-comparability claim is made beyond the published ratio.
4. **Fiction dropped.** The live page's cinematic layer (Tanvir–Nusrat motif, "Fictional prediction" pill) is omitted; the rebuilt report is evidence-only. Recorded in `editorial_review` so the drop is explicit, not silent.
5. **Corrections visible.** C-001 and C-002 appear in the `corrections` array, in their chapters (the-night; the-rush) and in the permanent log link.
6. **2,332 vs 2,331 kept unresolved.** The audited count 2,331 is used (as the claim register does); the live scene-heading difference is flagged in chapter, chart caption, limitations and editorial_review.
7. **Chart discipline.** Each chapter's SVG is the existing chart whose text matches that chapter's table and narrative. `blood-eid-adha.svg` and `blood-counting-definitions.svg` exist and agree with the data but are not referenced by any chapter (the Fitr chart opens chapter 1; the gap chart covers chapter 2). All referenced chart figures were diffed against the CSV/claim register — no invented series.
8. **Hotspot caveats carried.** Counts (8/6/6/5/4 = 29) are published audit outputs from the deduplicated 2022–2024 dataset; the public download's processed locations and absent operator field are stated (no operator attribution is asserted).
9. **No external fabrications.** All URLs are existing site paths or the DOI already published in the evidence appendix. No new interviews, quotes, right-of-reply claims, or post-publication verification claims.

## Arithmetic checks (recomputed with tools, matched to published values)
- 351 ÷ 15 = 23.4 deaths/day (published: 23.4, rounded 23) ✓
- 31,578 ÷ 5,480 = 5.7624 → 5.76, reported 5.8× ✓
- (312 − 262) ÷ 262 = 19.084% → 19.08% ✓ (C-002)
- 47,680 − 2,331 = 45,349 padding rows; 45,349 ÷ 47,680 = 95.11% ✓
- 2,331 ÷ 47,680 = 4.89% ✓
- 334 + 4 + 1,993 = 2,331 (2022/2023/2024 sub-years sum to the audited count) ✓
- 8 + 6 + 6 + 5 + 4 = 29 hotspot crashes ✓
- 100 − 41.56 = 58.44% rest-of-day ✓
- 10pm–6am = 8 hours; remaining 16 hours ✓

## Validation run
- JSON parses (verified on write; re-parsed in validation script).
- All `chart`, `image`, and local `url` references resolve to files on disk (validation script).
- All 8 chapters have ≥2 paragraphs; prose word count in target band (see script output).
- Related slugs (`the-impunity-machine`, `the-lead-belt`) exist as directories.
- Every provenance path exists.

## Known gaps (deliberately preserved, not repaired)
- 2,332 vs 2,331 scene-heading difference.
- dateModified disagreement: main page 2026-11-10 vs evidence appendix 2026-09-03 vs corrections 2026-09-03.
- "Six times the official count" (main-page meta) vs audited 5.76×/5.8×.
- Underlying RSF/BJKS Eid reports not archived; 351 not re-computable from bureau evidence.
- WHO/BRTA primary documents not archived; year alignment unverified.
- The evidence appendix references `data/BD-INV-001-dictionary.md`, which is not present in the repository.
