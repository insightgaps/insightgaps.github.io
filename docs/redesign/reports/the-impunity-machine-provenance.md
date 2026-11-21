# The Impunity Machine — provenance note

Companion to `editorial/reports/the-impunity-machine.json` (BD-INV-002). Written 2026-11-17 per `docs/redesign/REPORT_SCHEMA.md` and MASTER_PLAN.md; no production publication is implied by this draft.

## Files

| File | Role | Status |
|---|---|---|
| `editorial/reports/the-impunity-machine.json` | Scrollytelling authoring object | Written and validated |
| `docs/redesign/reports/the-impunity-machine-provenance.md` | This note | Written |

Exclusive writes limited to these two files. No HTML/CSS/JS, claim register, dataset, correction log, case-level record or protected file was edited. `investigations/the-impunity-machine/detailed/index.html` (case-level material) was not opened.

## Nature of the piece

Rebuild of the published BD-INV-002 investigation as scrollytelling: 8 chapters, 1,080 substantive words (intro 108 + chapter paragraphs 972), every rate carrying its denominator, every chapter citing register claims and dataset rows. Aggregate statistics only; zero case-level records.

## Source map

| Chapter | Claims / data used | Chart | Supporting route |
|---|---|---|---|
| `counting` | R-01; CSV rows 1–11 | `impunity-rates.svg` | `/claims/BD-INV-002.json`, `/data/BD-INV-002.csv` |
| `disposal` | C-003, C-004; evidence appendix | `impunity-disposal-vs-conviction.svg` | `/corrections/`, `/investigations/the-impunity-machine/evidence/` |
| `path` | R-04, R-07; methodology visual note (62–64%) | `impunity-survivor-path-aggregates.svg` | `/methodology/` subpage |
| `window` | R-07; CSV row 23; GA-012 | `impunity-v2-window.svg` | claim register, CSV |
| `lab` | R-03, R-04; CSV row 15; GA-007 | `impunity-dna.svg` | evidence appendix |
| `clock` | R-05; GA-003 | `impunity-90day-vs-wait.svg` | `/methodology/` subpage |
| `queue` | R-08; CSV rows 16–19 | `impunity-backlog.svg` | `/investigations/the-impunity-machine/tracker/` |
| `severity` | R-02, R-03, R-06; GA-001–GA-012 | `charts/new/impunity-v2-severity.svg` (only severity chart; exists on disk) | `/methodology/` subpage |

Corrections carried into the JSON: C-003 and C-004 (2026-09-03), text taken from `corrections/index.html`.

## Decisions and rationale

- **Denominator discipline is the spine.** 0.46% is presented exclusively as convictions ÷ OCC arrivals (310 / 66,711 = 0.4647%). It is never described as a rate among prosecuted trials; the CEDAW 53.52% figure is presented only as a disposal rate (C-003); the UK/India/South Africa comparator values are omitted because they were not found in the register, CSV or checked inventories (recorded as UNOBTAINED in the legacy v2 build report).
- **Disposal never conflated with conviction** in any chapter, table caption or chart caption; the 5,648 disposals of 2024 are explicitly not 5,648 convictions.
- **Legacy scene figures excluded.** The main page's SVG funnel stages (11,043 FIR / 16.6%, 8,767 charge sheets / 13.1%, "66,401 cases lost", 81-day DNA wait, 61/73-day urinalysis/semen delays) have no register, CSV or methodology provenance and are omitted; recorded in `editorial_review`.
- **Register precedence on conflicts.** The register's R-01 note ("twelve measurements") and the methodology page's "seven measurements" both survive, unreconciled; the 90-day limit is cited without statutory attribution (register says 2025 Amendment Ordinance, legacy chart says §20 WCRPA); the "zero in published sample" compliance wording in `impunity-90day-vs-wait.svg` is flagged against R-05's "confirmed absence, not a measured zero"; the backlog chart's "beyond 178,000" is flagged against the tracker's ≈150,000 (March 2025).
- **Source registry: 65** (54 Confirmed, 11 Supported) per C-004; the legacy 91 count is never used.
- **Model discipline.** R-06 stays at Supported/PROBABLE, presented as a model with the independence assumption, never as a count; the "1 in 4,650" figure is never multiplied with anything else.
- **Illustration flagged.** Hero `hero-impunity-machine-gemini.jpg` alt states it is an AI-generated illustration, not a documentary photograph; no case-level imagery is used.
- **Fictional motif dropped.** The legacy page's "Fictional prediction" framing is not carried into this object.
- **Dates.** `published` 2026-06-15 (page JSON-LD); `revised` 2026-09-03 (last logged correction); the legacy `dateModified` 2026-11-10 has no logged correction and is noted in `editorial_review`.

## Validation run (2026-11-17, executed via Hermes Python tooling)

- JSON parses (`json.load`); lint clean; no HTML markup in any text field.
- All required top-level keys present; `id` = BD-INV-002, `slug` = the-impunity-machine, `theme` = red, `status` = Published investigation.
- 8 chapters (schema allows 5–8), each with id/title/kicker/≥2 paragraphs/chart/caption/table/sources/source_note; substantive words 1,080 (schema range 700–1,300).
- Every chart path exists on disk (7 top-level SVGs + `charts/new/impunity-v2-severity.svg`); hero image exists; every `sources`/`resources` URL resolves to an existing file or directory `index.html`; all 6 `provenance` paths exist.
- Arithmetic recomputed with tool checks: 310/66,711 = 0.4647% → 0.46; 1,204/1,304 = 92.33%; 1,304−1,204 = 100; 17,544−5,648 = 11,896; 17,544/5,648 = 3.106 → 3.1×; 2,349/90 = 26.1; 2,349/365.25 ≈ 6.43 years; Model A 0.0146×0.59×0.025 = 0.021535% → 1 in ~4,643.6 (published "about 4,650"); Model B = 0.040014% → 1 in ~2,499; Model C = 0.2756% → 1 in ~362.8 (published "about 360"); floor 1 in ~294,118; ceiling 1 in ~362.8; 66,711−310 = 66,401; 50/64 = 78.125%; 14/64 = 21.875%.
- 2 corrections (C-003, C-004), 6 resources, 7 limitations, 8 editorial_review entries, 6 provenance paths, 2 related slugs (`blood-routes`, `the-lead-belt`).

## Uncertainty and limits preserved

- Denominators differ across all seven measurements and are never averaged; comparator rates absent from published sources.
- Derived values (100 processed samples; 22% within window) are labelled derived everywhere they appear.
- Pending cases approximate (two cutoffs); model tiers Supported with independence assumption and sensitivity bounds; 90-day compliance a confirmed absence, not zero; dictionary file `data/BD-INV-002-dictionary.md` cited by legacy pages is absent from this checkout.
- Measurement-count conflict (twelve vs seven) left for owner decision.

## Open editorial questions for the owner

1. Whether to reconcile "twelve measurements" (register) with "seven measurements" (methodology) and in which direction — affects chapter 1 wording and the rates table row count.
2. Whether the severity chapter's chart should stay at `charts/new/impunity-v2-severity.svg` or be promoted to `charts/` when the new chart set is finalized.
3. Whether the legacy funnel scene figures (11,043 / 8,767) should be re-sourced, or the exclusion recorded here stand permanently.
