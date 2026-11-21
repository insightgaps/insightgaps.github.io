# The Missing Variable — provenance note

Companion to `editorial/reports/the-missing-variable.json` (SYNTHESIS-001). Written 2026-11-17 per `docs/redesign/REPORT_SCHEMA.md` and MASTER_PLAN.md; no production publication is implied by this draft.

## Files

| File | Role | Status |
|---|---|---|
| `editorial/reports/the-missing-variable.json` | Scrollytelling authoring object | Written and validated |
| `docs/redesign/reports/the-missing-variable-provenance.md` | This note | Written |

Exclusive writes limited to these two files. No HTML/CSS/JS, claim register, dataset, correction log, or protected file was edited.

## Nature of the piece

Interpretive synthesis, explicitly NOT a fourth investigation: no new sources, no new factual claims, no person-level convergence, no multiplied or combined probability. It compares measurement and accountability gaps across the three published investigations. `noindex: true`; `published`/`revised` empty (no manufactured dates); `image` empty (no new art; report heroes belong to their reports); theme blue per schema.

## Source map

| Chapter | Claim register lines used | Chart | Supporting route |
|---|---|---|---|
| `shared-gap` (Synthesis) | BD-INV-001 R-02, R-05 · BD-INV-002 R-01, R-05, R-07 · BD-INV-003 R-03, R-04 | none (comparison table instead) | `/corrections/` |
| `undercount` (Roads) | BD-INV-001 R-01, R-02, R-05, R-07 | `/assets/img/charts/blood-gap.svg` | `/investigations/blood-routes/` |
| `denominator` (Justice) | BD-INV-002 R-01, R-05, R-06, R-07, R-08 | `/assets/img/charts/impunity-funnel.svg` | `/investigations/the-impunity-machine/`, `/methodology/` subpage |
| `proximity` (Environment) | BD-INV-003 R-01…R-06 | `/assets/img/charts/lead-counts.svg` | `/investigations/the-lead-belt/`, `/methodology/` subpage |
| `limits` | Cross-report caveats (see register notes) | none | `/corrections/`, `/methodology/` |

Corrections carried into the JSON: C-001 (2026-06-08), C-002…C-005 (2026-09-03), text taken from `corrections/index.html`.

## Decisions and rationale

- **Charts reused, not invented.** `blood-gap.svg` (31,578 vs 5,480), `impunity-funnel.svg` (attrition stages), `lead-counts.svg` (294→44→145→121) are the reports' own figures and captions state their caveats (definition difference; 0.12–3.66% range vs 0.46% headline denominator; 145 intersections ≠ 121 unique schools). `lead-exceedance.svg` was NOT used because it rounds Kathgora to 681,000 ppm while register R-03 records 680,872 ppm.
- **No convergence or compound-risk language.** The prior draft's fictional framing (Nusrat/Tanvir/ORACLE/MUKTI, "3 Systems, 1 Window") was dropped; nothing implies the three populations overlap.
- **Register precedence.** Where the prior draft or report prose conflicts with claim registers/corrections log, the register wins and the conflict is recorded in `editorial_review`.
- **Register-only figures.** "26,098 unrecorded deaths" and "82% concealed" (live-report slogans) were omitted; the register records the ratio and counts only. 65.2% Dhaka is kept as a MICS 2025 survey rate (≥3.5 µg/dL), not "poisoned".
- **5 chapters, 683 chapter words** (measured by script) — within the ~700-word synthesis budget; each chapter has 2 substantive paragraphs.

## Prior draft preservation

- The dirty working-tree copy of `investigations/the-missing-variable/index.html` (owner's cinematic draft, fictional-prediction framing) was read but NOT modified.
- It remains preserved in the working tree and in the owner's backup `../_redesign_backup_20261117_035837/working-tree.zip` (SHA-256 bab61389…, per PROGRESS.md).
- Discrepancies between that draft and the official records are listed in the JSON's `editorial_review` array (7 items): mislabelled C-001/C-002 in its appendix; "82%/26,098" slogans; "65.2% poisoned" wording; unregistered site attribution of the 59 m claim; compound-risk framing.

## Validation run (2026-11-17, script in %LOCALAPPDATA%\Temp\validate_mv.py)

- JSON parses (`json.load`), lint clean.
- All required top-level keys present; `id` = SYNTHESIS-001, `slug` = the-missing-variable, `theme` = blue, `noindex` = true, `published`/`revised` empty.
- 5 chapters, each with id/title/kicker/≥2 paragraphs/chart fields/sources/source_note; chapter paragraph total 683 words ≤ 700.
- Every non-empty `chart` exists on disk; every `sources`/`resources` URL resolves to an existing file or `index.html` directory on disk; all 8 `provenance` paths exist; no HTML markup in any text field.
- 5 corrections, 8 resources, 5 limitations, 7 editorial_review entries present.

## Uncertainty and limits preserved

- Different units/periods/definitions across reports; no individual-level linkage; projections (39,875 exposure instances; 1-in-4,650 model) are models with stated assumptions and sensitivity ranges; absence findings scoped to public records/analysed coordinates; Eid-2026 headline period outside the cleaned 2022–2024 map dataset.

## Open editorial questions for the owner

1. Whether the comparison table in chapter 1 should stay or the chapter stay purely textual.
2. Whether the final rendered page should carry a banner pointing readers to the three reports before the synthesis text (recommended given editorial-review status).
3. Whether the legacy cinematic page should later be replaced, archived, or linked as a "legacy visual version" once this synthesis is approved.
