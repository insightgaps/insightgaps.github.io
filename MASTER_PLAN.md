# Insight Gaps — redesign master plan

## Authority and scope
Current owner authorization: inspect, deeply research, redesign and implement the website; rebuild reports as scrollytelling. This authorizes new presentation and editorial drafts, not fabricated reporting or production publication. Retain `docs/publication/PRODUCTION_DEPLOYMENT_LOCK.md`, source protection, correction permanence and investigation/analysis separation. GitHub Pages remains main/root. No push, hosting changes, private-record edits or destructive cleanup.

## Measured baseline
[V] 452 tracked files; 33 editorial/support HTML routes; 157 HTML files excluded by the audit as commercial/preservation material. The exact population and paths are in `docs/redesign/research/route-inventory.json`. 464 tracked/untracked working files ZIP-backed up and individually hash-verified; 209 protected files hashed. The legacy build fails at missing `content/pages/pages.json`; `content/` and `config/` are absent. Search references an absent `/_pagefind/` bundle. `/analysis/` has no landing page. Four cinematic reports conceal most scenes without JS. Corrections and methodological caveats must survive the new design.

## Research basis and corrections to recommendations
See `docs/redesign/research/editorial-benchmarks.md` (8 newsroom references), `web-standards.md` (primary standards), `skills-review.md` (8 collected skill documents; not installed), and `site-audit.md` (route audit). Research is supporting evidence, not authority over the owner or measured code. Extraction failure does NOT prove another newsroom renders bodies exclusively client-side. Lighthouse cannot establish field INP or WCAG conformance. Performance budgets are project targets, not universal standards. Current hosting is GitHub Pages, not the historical Cloudflare notes in old scripts.

## One architecture
- Plain server-rendered static HTML with shared Jinja templates for redesigned entry pages and reports.
- New authoring inputs: `editorial/reports/*.json`, shared templates under `templates/editorial/`, minimal behavior under `assets/js/editorial.js`, isolated styles under `assets/css/editorial.css`.
- Existing root pages remain available; route-preserving enhancement for supporting and legacy pages. No framework migration.
- A deterministic render command updates only explicitly owned public HTML targets. A separate build packages an explicit public allowlist into `public/`, never repo/docs/git/backups/private material. Root is the deployment source, not an unreviewed mirror destination.
- Search: small build-generated local index over an explicit public editorial allowlist; no private data or draft article text indexed. No analytics, network search API, newsletter or fake submission backend.
- Do not overwrite `assets/css/style.css` or old `scrollytelling.js`: protected commercial pages can depend on them. New design is opt-in with its own stylesheet.

## Design decision
Primary site surface: Explore. Article surface: Learn. Original visual direction: **Civic Ledger**. White paper, dark ink, deliberate red editorial accent; strong asymmetric type, fine rules, visible reporting metadata, photographic-looking illustrations clearly labelled. Homepage balances a lead investigation against a compact evidence index. Scrollytelling uses ordinary document scroll, chapter anchors and sticky figures, not scroll hijacking. Motion is an enhancement; nothing essential fades to invisible by default.

## Report coverage
| Report | Output | Editorial boundary |
|---|---|---|
| Blood Routes | `/investigations/blood-routes/` | Rebuild from claim register, CSV, evidence appendix and corrections; preserve periods and counting caveats |
| The Impunity Machine | `/investigations/the-impunity-machine/` | Distinguish arrivals, cases, disposal and conviction denominators; no case identity exposure |
| The Lead Belt | `/investigations/the-lead-belt/` | Distinguish school/site intersections, unique schools and projected exposure instances; no causal health attribution from proximity |
| The Missing Variable | `/investigations/the-missing-variable/` | Interpretive synthesis of the three published investigations, not a new causal finding; noindex until editorial approval |
| Detailed/alternate report routes | Existing URLs retained, common shell and chapter navigation where appropriate | Preserve historical body and status; banner legacy versions and route to current report, do not silently rewrite evidence |
| Evidence/methodology/tracker pages | Existing URLs retained, readable supporting design | Do not turn source tables into ornamental animation |
| Property-preservation commercial reports, lessons and operations | Original files retained byte-for-byte; new public analysis/learning entry points link to existing material only | Protected client data/app not rewritten by broad creative authorization |

## Build sequence
1. Verify research and baseline; document all scope exclusions.
2. Draft four evidence-bound report objects and provenance notes; validate references and arithmetic against preserved source files.
3. Build shared visual system, navigation/footer, home and investigation/archive/search entries.
4. Render the four reports: opening scene, chapter navigation, prose + sticky evidence figures, accessible underlying tables, limitations/methods, dated corrections, source/download links, related reports.
5. Repair contact (real mailto, honest channel warning), analysis entry and learning entry; integrate supporting routes without changing their evidence text.
6. Repair packaging and validation; run twice and compare output hashes.
7. Run browser interaction, mobile/reflow, no-JS, reduced-motion, print and link checks. Fix observed failures before delivery. Review copy and design separately.

## Acceptance criteria
- Every old public HTML path preserved or explicitly excluded; no missing investigation/trust pages.
- All four primary narratives render meaningful text without JS; all sections visible in reduced-motion/read mode; chapter links function.
- Existing factual material has per-chapter claim/evidence provenance, no invented interviews or quotes; contradictory legacy claims listed as editorial-review items, not papered over.
- Protected file hashes unchanged; corrections main-content text unchanged; no case records newly exposed in search.
- All new pages have descriptive titles, canonical URLs, one h1, semantic landmarks and accessible names; motion toggle, mobile navigation and search work with keyboard.
- At 320/390/768/1440 CSS px: no accidental page overflow; controls target 44px where practical; readable prose at least 17px; clear focus and sufficient contrast.
- Search returns known title/phrase; no results state and unavailable-index state work; no-JS browse path exists.
- Local budget targets: CSS <=30KB gzip, JS <=20KB gzip, image alternatives sized for mobile. Field performance and human screen-reader testing remain explicit post-review checks, not fabricated local claims.
- Build and automated tests run successfully; local preview exercised. No production publication without owner instruction.

## What this plan refuses to do
No new allegations dressed up as design copy. No invented donors, staff, secure dropbox, subscriber counts, awards or impact statistics. No forced registration. No deletion of alternate reports. No automatic translation of high-stakes claims without editorial review. No claim that this is objectively the best website or that an automated score proves accessibility compliance.
