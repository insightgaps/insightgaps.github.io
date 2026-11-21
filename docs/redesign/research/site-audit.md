# Insight Gaps — Site Route & Build Audit (Research)

**Generated:** 2026-11-17 (UTC+06) · **Method:** machine-counted; `git ls-files` + stdlib HTML parse of all public routes + live HTTP HEAD probes. Read-only: no site content edited, no build run, no git state changes, no push. Parent's 4 dirty files and protected trees untouched (sha256 baseline recorded in route-inventory.json).

**Machine counts** (authoritative ledger: `route-inventory.json` + `audit-tools/ledger.json`):
- **452 tracked files** → **33 public HTML routes** (33 route records: type, title, canonical, H1, meta, og, CSS/JS deps, forms, refs, broken refs), 125 public assets, 101 excluded (templates/docs/tests/scripts/scratch).
- **193 protected files** (analysis/ 191 + preservation/ 2, 157 HTML incl. 108 DEMO-P-* property records) — inventoried **metadata-only** (path+size), contents never read.
- 38 sitemap URLs (all resolve to files), 58 live probes, **3 live failures**.

## Priority defects

**P1 — broken in production (live-verified 404):**
1. `/analysis/` nav + footer link 404s live; no `analysis/index.html` exists (site.json nav points there; sitemap omits it).
2. Search page loads `/_pagefind/pagefind-ui.css|js` → 404 live. Repo ships bundle at `/pagefind/` (no underscore) with **no index fragments** (no wasm/fragment dirs); `package.json` absent so the page's documented `npm run search:index` step cannot run. Search degrades to an "unavailable" message.

**P1 — build pipeline fail-closed:**
3. `content/`, `config/`, `corrections.log.jsonl`, `public/` all absent → legacy `scripts/build.py` cannot run (parent verified `FileNotFoundError: content/pages/pages.json`, fails before writes); `wrangler.toml` Pages pipeline and `validate.py` (build-output only) are non-functional as shipped.
4. **Stale hosting/trust metadata:** `site.json` hosting_note + `wrangler.toml` say "Cloudflare Pages"; deployment lock + `CNAME` (`www.insightgaps.com`) + live behavior = GitHub Pages root. Contradiction needs owner decision.

**P2 — editorial/trust/UX:**
5. Duplicate trust pages: root `corrections/`+`methodology/` vs `trust/corrections/`+`trust/methodology/` are byte-identical (sha256 equal); trust/* canonicals point at root copies. AGENTS.md forbids removing trust pages → needs owner ruling on which tree is canonical.
6. 9 legacy/alternate article routes (blood-routes -v2/-story/-best, impunity -v2/-best + /detailed/ + /tracker/, lead-belt -v2/-best). 5 are noindex drafts; **3 `-best` pages are indexable** (no robots meta) and unlinked; detailed/tracker unlinked.
7. **No-JS cinematic failure:** all 4 scrollytelling mains ship 4 of 5 scenes with initial class `is-inactive` (CSS opacity:0, pointer-events:none), no `<noscript>` fallback; 500vh scroll track renders mostly blank without JS. Scene key-figure content visually unreadable no-JS (present in DOM).
8. Contact page: no form, no backend, no mailto link — email only in prose (governance planned Formspree; zero actionable state).
9. Orphans: `theme-toggle.js` referenced by no page; 10 `HP_*.svg` (root + assets/img) referenced by no tracked HTML; `investigations/the-lead-belt/methodology/` unlinked from its main (impunity's equivalent is linked); claim registers `/claims/*.json` linked only from draft/alt pages, never from published mains (llms.txt advertises them).
10. Known-missing owner-held datasets (4, per build KNOWN_MISSING_DOWNLOADS); lead-belt methodology's replication command cites absent `BD-INV-003_LeadBelt_MasterDataset_v5.csv`.

## Healthy state (verified)
- All 38 sitemap URLs resolve to files; all 3 `investigations.json` items + 3 feed entries resolve; **only 1 page has broken local refs** (search `/_pagefind/*`); og:image absolute on all routes; custom `404.html` present; evidence page's 3 CSVs exist; `/privacy/` unlinked by design (OAuth consent); `/preservation/`+`/in-progress/` robots-disallowed and noindex (intended zero-state scaffolds BD-INV-004..007).

## Deliverables (this directory)
- `route-inventory.json` — full machine inventory: counts, per-route records, protected-tree metadata, manifest cross-checks, live probes, audit findings, dirty-file sha256.
- `site-audit.md` — this file.
- `audit-tools/route_audit.py` (regenerates inventory; repeatable), `audit-tools/live_check.py` (live probes), `audit-tools/ledger.json` (counts), `audit-tools/external_links.txt`.

**Open gaps:** Cloudflare/account-level state not inspectable from repo; browser-based interaction checks not run (browser is parent's desktop preview, left untouched); protected tree content intentionally not read — rebuild scope for it is owner's call.
