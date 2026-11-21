# Build & Validation Repair — Root-Source Packaging

Status: implemented and verified (2026-11-18). Covers MASTER_PLAN step 6
("Repair packaging and validation; run twice and compare output hashes")
plus the packaging/validation completeness and gating repairs.

## What was broken

The legacy `scripts/build.py` was a Jinja content pipeline reading
`content/pages/pages.json`, `content/investigations/*/investigation.json`,
`config/*.toml` and `corrections.log.jsonl`. None of those exist in the repo.
`scripts/sync_root.py` mirrored `public/` back into the root for a broken
Cloudflare setup — its `--clean` once deleted tracked source files.
`scripts/validate.py` depended on dead build outputs and masked broken
links behind blanket baselines (`/_pagefind/`, all `/data/*`).

## Repaired architecture

- **Root is the deployment source.** GitHub Pages serves the repo root
  (deployment lock). `scripts/build.py` *packages* an explicit public
  allowlist from the root into `public/` — it never mirrors anything back
  into the root.
- **`public/` is a build artifact** (gitignored), owned by the build and
  marked by `public/.build-manifest.json`.
- **Validation is scoped** to the managed editorial pages; protected trees
  are excluded from content validation; nothing is masked — broken links,
  broken fragments, bad metadata and bad data all gate the artifact.

## Build (`scripts/build.py`)

```
python scripts/build.py [--root PATH] [--public PATH] [--incremental]
```

API: `build(root=ROOT, public=PUBLIC, incremental=False) -> manifest dict`;
`BuildError` for any failure. Fail-closed: every allowlisted path must exist —
a missing source raises `BuildError` naming the path and produces no output.

### Explicit allowlist (root-relative)

- `ALLOWLIST_ROUTES` — the 34 public HTML routes: 33 original audit routes
  + the analysis landing. All legacy/-best alternates retained; expected
  noindex via robots meta.
- `CONDITIONAL_ROUTES = ["learn/index.html"]` — parent-owned route packaged
  **when the file exists**; absence is reported on stdout and in the
  manifest (`conditional_missing`), not a build failure. When the parent
  creates `learn/index.html` it is automatically packaged and validated as
  a managed route. **Dependency: parent must create learn/index.html.**
- `ALLOWLIST_DIRS = ["assets", "claims", "pagefind"]` — copied as trees.
  Per-file entries duplicating a tree entry are a config error (dedupe).
- `ALLOWLIST_FILES` — ads.txt, feed.xml, llms.txt, llms-full.txt,
  robots.txt, sitemap.xml, **search-index.json** (REQUIRED: fail-closed
  until the parent generates it — generated 2026-11-18), favicon.png, the
  five HP_*.svg assets, **CNAME**, **.nojekyll**. No assets/ per-file
  duplicates (assets/css and assets/js are already copied via the tree).
- `PUBLIC_DATA_FILES` — approved public evidence datasets ONLY:
  `data/BD-INV-001.csv`, `data/BD-INV-002.csv`, `data/BD-INV-003.csv`,
  `data/blood_routes_accidents.json`. `data/` is **never copied
  recursively**; cases/leads/monthly/osm_schools/geo_verification/master
  workbooks stay excluded.
- `PROTECTED_VERBATIM = ["analysis/property-preservation", "preservation"]`
  — existing client exposure preserved **byte-for-byte**, never rewritten;
  the original preservation/ tree keeps its 2 public HTML routes.
- `PUBLIC_SOURCE_FILES` — single-file exception to FORBIDDEN_TOP:
  `methods/analyze.py` (protected analysis source) may be packaged VERBATIM
  only when explicitly listed there (never edited). Any other methods/ path
  stays refused.

### Exclusions (never packaged, enforced twice)

`docs/ templates/ editorial/ scripts/ tests/ .git/ scratch/ backups/
methods/ content/ config/ preservation/ public/ __pycache__/ .github/` plus
`site.json`, wrangler/AGENTS/README/LICENSE/plans/requirements and any
`_redirects`/`_headers` — with the three named exemptions: approved data
files, protected verbatim trees, the single methods/analyze.py exception.
No unapproved data and no private material in the artifact. The build never
writes DNS/hosting files.

### Protected integrity (baseline hash gate)

Before any copying, files under `PROTECTED_VERBATIM` (and listed
`PUBLIC_SOURCE_FILES`) are hashed against
`docs/redesign/baseline/protected.json` (tracked entries). Any mismatch
fails the build **before copying** ("protected file hash changed since
baseline"). Only hashes are read — no client data.

### Output safety (fail before copying)

`--public` refuses: the source root itself, any ancestor of it, the home
directory or an ancestor of it, filesystem roots, and any path inside the
source root other than the default `public/`. Explicit outputs must live
outside the source root.

### Staging and symlink guard

Staging happens in the Hermes cache scratch dir (fallback: valid `$TMPDIR`,
then system temp) — never inside `public/` or the source root. Symlinks
escaping the source root or pointing into excluded trees are refused
(BuildError). Tree walks skip `__pycache__`/`*.pyc`.

### Safety and modes

| Mode | Condition | Behavior |
|---|---|---|
| fresh | `public/` absent | staged dir moved into place |
| replace | `public/` exists with valid manifest (build-owned) | old dir moved aside, staged dir swapped in, old removed only after success |
| incremental (`--incremental`) | any existing `public/` | copies in, **never deletes**; files present but not produced are reported as `manifest["stale"]` and on stdout |
| refused | `public/` exists without a valid manifest | `BuildError`, foreign files untouched |

The ownership marker requires `format`, a `files` list and a valid `mode` —
a format-only file is not a marker. The manifest records per-file
sha256/size **read back from the staged output bytes**, the mode, the
allowlist, conditional-missing routes, baseline verification counts and the
stale list — rebuilds are deterministic.

## Validation (`scripts/validate.py`)

```
python scripts/validate.py [--public PATH] [--base URL]
```

API: `run(public: Path, canonical_base: str | None = None) -> Report`
(`report.errors`, `report.warnings`, `report.ok`). Exit 0 = deployable.

- **No blanket link baselines.** `/_pagefind/*`, `/data/*` and every other
  broken internal href/src is an ERROR. Approved data files
  (`/data/BD-INV-*.csv`, `/data/blood_routes_accidents.json`) resolve
  because they are packaged; anything else under `/data/` errors.
- **Fragments validated against actual target IDs.** Internal links with
  `#fragment` must match a real `id`/`name` on the target page (same-page
  fragments against the page itself). Legacy mismatches may be tolerated
  ONLY as precise `FRAGMENT_BASELINES` entries (exact route + exact href +
  documented reason); the list is currently empty.
- **Required page metadata:** exactly 1 `<title>`, 1 canonical, meta
  description, absolute og:image (missing og:image warns), exactly 1
  `<main>` landmark, exactly 1 `<h1>`.
- **Trust alias routes validated explicitly, not as warnings:**
  `/trust/corrections/` and `/trust/methodology/` must be noindex, their
  canonical must point EXACTLY at `/corrections/` / `/methodology/`, and
  the target route must exist in the output. A valid alias produces no
  warning; any deviation is an error.
- **CSS url() references** checked in packaged `.css` files and in inline
  `<style>` blocks of managed pages (relative to the file's directory;
  absolute/http/data/# skipped).
- **Approved evidence data re-verified in the output:**
  `blood_routes_accidents.json` — records must be objects with valid
  latitude/longitude ranges, non-negative integer deaths/injuries, and
  `bus_name`/`bus_operator` strictly null (client-data leak gate).
  `BD-INV-*.csv` — header row, ≥3 columns, no bus/operator columns; rows
  with FEWER fields error, rows with extra fields warn (unquoted commas in
  the free-text notes column — the shipped BD-INV-001.csv row 10 has one).
- **Generated search index** (`/search-index.json`): non-empty list of
  records; each record has a url/title/text; every url must resolve in the
  output and must NOT point at a noindex page (drafts must not be
  searchable).
- **Sitemap (when supplied):** `<loc>` URLs must be unique, must start
  with the canonical base, and must resolve in the output (errors).
  noindex managed pages must be ABSENT (error if listed). Indexable
  self-canonical managed routes MUST appear (error if missing; 404.html
  exempt). `404.html` requires its own self-canonical (`/404.html`).
- **Protected trees invisible:** `/analysis/property-preservation/**` and
  `/preservation/**` are excluded from metadata/link/leak checks.
- Unmanaged HTML in the output warns (not an error). Leak scan (secrets/
  private-name patterns) on managed pages. Manifest hash/size re-checked
  against actual output bytes.

## sync_root (`scripts/sync_root.py`)

Inverted-architecture correction. Default: prints the root-source
architecture report, performs **no writes**, exits 0. `--clean` **refuses**
(exit 2, deletes nothing) — root paths are tracked source; wholesale
deletion deleted source files in 2026-09-03 and must never be automated.

## Pipeline contract (for the render stage)

Root is source. The render command (`scripts/render_editorial.py`, parent's
ownership) writes its owned HTML targets **at the root**, then:

1. `python scripts/build.py` — packages the allowlist into `public/`
   (fails until `search-index.json` and `learn/index.html` exist).
2. `python scripts/validate.py` — gates the artifact.
3. `python tests/test_build.py && python tests/test_validate.py` — stdlib
   unittest, no installs.

Because `replace` mode swaps the owned `public/` wholesale, never render
directly into `public/` and never run concurrent root builds while agents
are editing (single-writer rule).

## Verified results (this repair, 2026-11-18)

- `python tests/test_build.py` — **35 tests, 34 OK + 1 skipped** (real
  symlink creation needs platform privilege; the guard logic is separately
  unit-tested via fakes). Covers: missing-content fail-closed (incl.
  search-index.json), exclusions, per-file/tree dedupe refusal, verbatim
  protected + preservation trees, baseline hash mismatch/match, conditional
  learn route, methods/analyze.py single-file exception, symlink guard,
  CNAME/.nojekyll, no hosting files, fresh/replace/incremental/refusal,
  manifest hashes read back from output, ownership marker validity,
  determinism, root-source byte-identity after builds, output-dir safety
  refusals, staging-dir selection, sync_root no-op/refusal.
- `python tests/test_validate.py` — **44 tests, 44 OK**. Covers: broken
  internal links (incl. `/_pagefind/` and unapproved `/data/` links) as
  errors, approved data links resolving, fragments (pass + missing),
  metadata gates (title/canonical/description/og:image/main/h1), trust
  alias valid/invalid/missing-noindex/wrong-target/missing-target, 404
  canonical, CSS url() and inline style checks, sitemap uniqueness/noindex
  absence/indexable coverage/host checks, search-index validity/broken
  urls/noindex targets/malformed/empty, data integrity (bus-name leak,
  bad coordinates, short CSV row error, excess-field CSV row warning),
  protected-tree invisibility, unmanaged warnings, learn route validation.
- Read-only gate dry-run against the current source root (no build
  performed): 5 real errors remain, all owned by other agents —
  `investigations/the-lead-belt-best/index.html` has 0 `<h1>` (support
  child), and the current parent-owned sitemap still lists 4 noindex
  managed pages (`/investigations/the-impunity-machine/detailed/`,
  `/tracker/`, `/trust/corrections/`, `/trust/methodology/`). Warnings:
  missing og:image on analysis/archive/investigations/search pages;
  BD-INV-001.csv row 10 extra field (documented above).

## Dependency blockers (owner rulings / parent work pending)

1. **sitemap.xml regeneration (parent):** current sitemap lists noindex
   managed pages (see above) — the gate errors until regenerated without
   them and with `/learn/` added once learn/index.html exists.
2. **learn/index.html (parent):** conditional route — build reports it
   missing until created; the sitemap gate then requires `/learn/` present.
3. **the-lead-belt-best h1 (support child):** 0 `<h1>` on a managed
   noindex legacy page — the metadata gate errors until fixed.
4. Real symlink creation tests skip on this host (no symlink privilege);
   the guard logic itself is unit-tested and green.
