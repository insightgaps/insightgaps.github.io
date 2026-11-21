# The Lead Belt — provenance note

Companion to `editorial/reports/the-lead-belt.json` (BD-INV-003). Written 2026-11-17 per `docs/redesign/REPORT_SCHEMA.md` and MASTER_PLAN.md; no production publication is implied by this draft.

## Files

| File | Role | Status |
|---|---|---|
| `editorial/reports/the-lead-belt.json` | Scrollytelling authoring object (7 chapters, 1,178 prose words) | Written and validated |
| `docs/redesign/reports/the-lead-belt-provenance.md` | This note | Written |

Exclusive writes limited to these two files. No HTML/CSS/JS, claim register, dataset, correction log, or protected file was edited; nothing committed or pushed.

## Source map

| Chapter | Register lines used | Chart | Supporting route |
|---|---|---|---|
| `counting` (Counting) | R-01, R-02 | `/assets/img/charts/lead-counts.svg` | `/investigations/the-lead-belt/methodology/` |
| `proximity` (Proximity) | R-02 | `/assets/img/charts/lead-schematic.svg` | `/investigations/the-lead-belt/evidence/`, methodology |
| `projection` (The number) | R-05 | `/assets/img/charts/lead-exposure-projection.svg` | `/corrections/` (C-005) |
| `toxicity` (Soil) | R-03 | none — table only (see decisions) | evidence appendix |
| `zones` (Severity) | R-08 | `/assets/img/charts/new/lead-critical-zones.svg` | `/corrections/` (C-005) |
| `blood` (Population) | R-06 | `/assets/img/charts/lead-divisions.svg` | evidence appendix |
| `reckoning` (Reckoning) | R-04, R-07 | `/assets/img/charts/new/lead-timeline-2003-2026.svg` | evidence appendix |

Base files read: `claims/BD-INV-003.json`, `data/BD-INV-003.csv`, `corrections/index.html` (C-005 card), `investigations/the-lead-belt/index.html` + `methodology/` + `evidence/`, `docs/redesign/REPORT_SCHEMA.md`, MASTER_PLAN.md, AGENTS.md.

## Mandatory distinctions enforced

- **145 school–site intersections vs 121 unique schools** (chapter 1): 24 overlap instances counted once per site; never merged.
- **39,875 modelled exposure instances, NOT tested or poisoned children** (chapter 3, dek, limitations): R-05 graded Supported; the words "poisoned children" never appear in the report.
- **Unique-school estimate 33,275** (121 × 275), audited range 24,650–50,750 (chapter 3).
- **Archived snapshot 166 / 51 / 125 vs headline 145 / 44 / 121** (chapter 1 + limitations): documented replication difference, not a silent correction.
- **68 designated critical zones vs 65 sites exceeding 100,000 ppm** (chapter 5): distinct audited figures, per R-08 and C-005.
- **59 m scoped to featured site BD-4591** (chapter 2), per C-005.
- **400 ppm = historical comparator, not a universal safe threshold** (chapter 4 + limitations).
- **C-005 preserved** verbatim in spirit in the `corrections` array; 507→93 upazila correction carried into chapter 1 and editorial_review.

## Decisions and rationale

- **`lead-exceedance.svg` rejected for the toxicity chapter.** It rounds peak values (681,000 / 330,000 / 297,600 ppm) against register values (680,872 / 330,001 / 297,787) and adds a 1,200 ppm industrial reference absent from the claim register. Per the schema rule that a chart's numbers must agree with the exact scope, the chapter uses a table of exact assay values and records the rejected chart in `editorial_review` (also consistent with the sibling synthesis note).
- **Six charts reused, none invented**: `lead-counts.svg`, `lead-schematic.svg`, `lead-exposure-projection.svg`, `new/lead-critical-zones.svg`, `lead-divisions.svg`, `new/lead-timeline-2003-2026.svg`. Each was text-extracted and checked against the CSV/register before use; chapter tables mirror each chart's exact rows (division table restricted to the chart's six rows; timeline table restricted to the chart's milestones).
- **Register precedence.** Where the live visual-essay page or chart captions conflict with the claim register or correction log (rounding, causal lines, dates, labels), the register wins and the conflict appears in `editorial_review` (5 items), not in the narrative.
- **`lead-chain.svg` not used**: its caption carries a causal attribution line the register does not establish; the industry split (6 formal / 6,000+ informal, ~30/70%) is stated without it.
- **Dates**: `published` 2026-05-25, `revised` 2026-09-03, per C-005 and `data/investigations.json`. The live page's structured data (2026-07-20 / 2026-11-10) is flagged in `editorial_review`, not silently adopted.
- **Original prose, not a reskin**: the live page is a scrubbed boat-model visual essay with terse narration; this draft is a fresh readable account structured as counting → proximity → projection → soil → severity → population → reckoning, with the modelling caveats carried in the narrative itself.

## Validation run (2026-11-17, script in Hermes scratch dir `lb_validate.py`)

- JSON parses (`json.load`), lint clean; all 21 required top-level keys present.
- 7 chapters (budget 5–8), each with id/title/kicker/≥2 paragraphs/chart fields/table/sources/source_note.
- Prose word count: intro 139 + chapters 168/127/163/162/92/133/194 = **1,178 total** (budget 700–1,300).
- Tool arithmetic verified: 680,872÷400=1,702.18; 330,001÷400=825.0; 297,787÷400=744.47; 145×275=39,875; 121×275=33,275; 145−121=24; 24×275=6,600; 39,875−33,275=6,600; 100,000÷400=250.
- Every `image`, `chart`, `sources` URL, `resources` URL, `provenance` path and `related` slug resolves to an existing file/directory on disk; no HTML markup in any text field.
- `tests/test_validate.py` (repo validator fixtures) could not be exercised: it requires `corrections.log.jsonl`, which is absent from this checkout (pre-existing repo gap; not created here, outside writer scope).

## Uncertainty and limits preserved

Master dataset v5 absent from repo (full independent re-run impossible — stated, not substituted); snapshot drift (166/51/125 vs 145/44/121) documented rather than merged; 39,875 is a census-based projection; MICS shares are population survey rates; proximity is not causation; 400 ppm is a comparator, not a safety line; zero-remediation scoped to the public record at analysed coordinates; Lancet figures are modelled estimates, not counted deaths.

## Open editorial questions for the owner

1. Whether the rejected `lead-exceedance.svg` should be regenerated with exact register values before the toxicity chapter gains a chart.
2. Whether the live page's structured-data dates (2026-07-20 / 2026-11-10) should be reconciled to C-005's 2026-05-25 / 2026-09-03.
3. Whether the "Industrial Core / Highest Risk" divisional label in the published evidence table should be softened to the neutral survey framing used in chapter 6.
