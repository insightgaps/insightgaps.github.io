# Insight Gaps redesign implementation ledger

Status: active local redesign. This is not a deployment approval.

| Existing public route | Current disposition | New authored source | Output owner | Publication state |
|---|---|---|---|---|
| `/` | Rebuilt Civic Ledger home; separates reports, analysis, synthesis, trust | `index.html` | Root source | Local only; gate pending |
| `/investigations/` | Rebuilt: three published reports, no fictional prediction | `investigations/index.html` | Root source | Local only; gate pending |
| `/investigations/blood-routes/` | Eight source-mapped chapters, figures, tables, corrections, limits | `editorial/reports/blood-routes.json` + `templates/editorial/report.html` | Renderer | Local only; content audit pending |
| `/investigations/the-impunity-machine/` | Eight source-mapped chapters, denominator discipline, aggregates only | `editorial/reports/the-impunity-machine.json` + shared template | Renderer | Local only; content audit pending |
| `/investigations/the-lead-belt/` | Seven chapters, pair/school distinction, projection/survey caveats | `editorial/reports/the-lead-belt.json` + shared template | Renderer | Local only; content audit pending |
| `/investigations/the-missing-variable/` | Five-chapter comparison, noindex, not an individual prediction/fourth report | `editorial/reports/the-missing-variable.json` + shared template | Renderer | Editorial draft, noindex |
| `/analysis/` | New separate-track landing page; only points to existing fictional demo | `analysis/index.html` | Root source | Local only; QA pending |
| `/archive/` | Existing chronological index still unstyled, unfiltered | Existing route | Pending | Route retained; functionality/design not yet rebuilt |
| `/search/` | Existing Pagefind points to absent `/_pagefind/`; repo only has partial `/pagefind/` | Existing route | Pending | Broken/unfinished; do not claim operational |
| `/about/`, `/contact/`, `/evidence/`, `/methodology/`, `/corrections/`, `/trust/*`, `/privacy/`, `/in-progress/`, `/404.html` | Existing content remains; shared redesign migration/metadata review pending | Existing sources | Pending | Routes retained |
| Alternate/version routes (9) | Existing files retained unless noted; `-best` alternates not packaged or sitemap-promoted while status unresolved | Existing originals | Source retained | Exclusion requires explicit route acceptance review |
| `/investigations/*/evidence/`, detailed, methodology, tracker | Historical/support pages retained; styling migration and route assertions pending | Existing originals | Source retained | Evidence preserved |
| `/analysis/property-preservation/**` | Never rewritten. Whole protected app copied verbatim by the build; 191 entries were in the first baseline | Original files | Protected | Hash gate mandatory |

## Public-data package allowlist
Only these datasets may be copied into `public/data/`: `BD-INV-001.csv`, `BD-INV-002.csv`, `BD-INV-003.csv`, `blood_routes_accidents.json`. Never recursively copy `data/`; explicitly exclude cases, leads, monthly, point locations and internal geoverification reports. Verify exact set from manifest.

## Known implementation gaps
- Search has a 404 bundle path and lacks an index-generation path.
- Archive has no topic/status filters yet.
- Sitemap/robots deployment posture is only partly reconciled; production lock itself stays unchanged.
- Existing homepage legacy CSS remains globally loaded; check collision between old style.css and new editorial CSS in a real browser.
- No mobile/browser no-JS tests yet. Do not claim accessibility conformance or real field performance.
- Existing 4 local user edits and 12 scratch scripts remain untouched.
