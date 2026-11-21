"""Build packaging tests — stdlib unittest only.

The build is a root-source packaging stage: an explicit public allowlist is
copied from the repo root into public/. These tests exercise the packaging
contract on scratch fixture roots:

  * fail-closed on missing allowlisted content (named in the error),
    including the generated search-index.json,
  * explicit allowlist only — source/private dirs never packaged, no
    unapproved data/, per-file duplicates of tree entries refused,
  * protected analysis/property-preservation AND preservation trees
    preserved byte-for-byte, hashed against the protected baseline,
  * conditional parent-owned routes (learn/index.html) packaged when present,
  * single-file methods/analyze.py exception to FORBIDDEN_TOP,
  * CNAME/.nojekyll preserved, no DNS/wrangler files ever written,
  * no destructive removal: staging + safe replace of owned public/ only;
    incremental mode never deletes and reports stale files via manifest;
    the source root is never deleted,
  * output safety: --public refuses the source root, ancestors of it, the
    home directory, filesystem roots, and any in-root path other than
    public/ — failing BEFORE any copying,
  * staging uses the Hermes scratch dir (or $TMPDIR), never inside public/,
  * symlinks escaping the source root or pointing into excluded trees are
    refused.

Also covers sync_root: default is a no-op architecture report (must never
clobber root source); --clean refuses.

Run: python tests/test_build.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import build as buildmod          # noqa: E402
import sync_root as syncmod       # noqa: E402

# Byte payload that must survive the build untouched (non-UTF-8 on purpose).
PROTECTED_BYTES = b"<!doctype html><title>PP</title>\x00\xff\xfe protected app bytes\n"

# Fixture page that satisfies the metadata gate (1 title, description,
# self-canonical, absolute og:image, 1 <main>, 1 <h1>).
def page_fixture(route: str, canonical: str, robots: str = "") -> str:
    return ("<!doctype html><html><head><title>Fixture</title>"
            '<meta name="description" content="Fixture">'
            f"{robots}"
            f'<link rel="canonical" href="{canonical}">'
            '<meta property="og:image" '
            'content="https://www.insightgaps.com/assets/img/og-image.png">'
            '</head><body><main id="main-content"><h1>Fixture</h1>'
            "</main></body></html>")


def route_for(rel: str) -> str:
    if rel == "index.html":
        return "/"
    if rel.endswith("index.html"):
        return "/" + rel.removesuffix("index.html")
    return "/" + rel


def seed_root(root: Path, *, missing: set[str] | None = None,
              protected: bool = True, junk: bool = True) -> None:
    """Build a scratch root that satisfies the default allowlist."""
    missing = missing or set()
    for rel in buildmod.ALLOWLIST_ROUTES:
        if rel in missing:
            continue
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            "<!doctype html><html><head><title>t</title></head><body>x</body></html>",
            encoding="utf-8")
    for rel in buildmod.ALLOWLIST_FILES:
        if rel in missing:
            continue
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if rel == "CNAME":
            p.write_bytes(b"www.insightgaps.com\n")
        elif rel == ".nojekyll":
            p.write_bytes(b"")
        elif rel == "search-index.json":
            p.write_text('[{"url":"/","title":"Home","text":"fixture"}]',
                         encoding="utf-8")
        else:
            p.write_text("fixture", encoding="utf-8")
    for d in buildmod.ALLOWLIST_DIRS:
        if d in missing:
            continue
        (root / d).mkdir(parents=True, exist_ok=True)
        (root / d / "sample.txt").write_text("asset fixture", encoding="utf-8")
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    for rel in buildmod.PUBLIC_DATA_FILES:
        if rel == "blood_routes_accidents.json":
            (data_dir / rel).write_text(
                '[{"id":"A1","lat":23.7,"lon":90.4,"deaths":1,"injuries":2,'
                '"bus_name":null,"bus_operator":null}]', encoding="utf-8")
        elif rel.endswith(".csv"):
            (data_dir / rel).write_text(
                "measure,value,source,notes\nWHO deaths,31578,WHO,note\n",
                encoding="utf-8")
        else:
            (data_dir / rel).write_text("approved public fixture",
                                        encoding="utf-8")
    if junk:
        for rel in ("cases.json", "leads.json", "monthly.json",
                    "osm_schools.geojson", "geo_verification_report.md",
                    "investigations.json"):
            (data_dir / rel).write_text("sensitive/unapproved fixture",
                                        encoding="utf-8")
    if protected:
        pp = root / "analysis" / "property-preservation"
        pp.mkdir(parents=True, exist_ok=True)
        (pp / "index.html").write_bytes(PROTECTED_BYTES)
        (pp / "os" / "sub").mkdir(parents=True, exist_ok=True)
        (pp / "os" / "sub" / "page.html").write_text("protected subpage",
                                                     encoding="utf-8")
        pv = root / "preservation"
        pv.mkdir(parents=True, exist_ok=True)
        (pv / "index.html").write_bytes(PROTECTED_BYTES)
        (pv / "exam").mkdir(parents=True, exist_ok=True)
        (pv / "exam" / "index.html").write_text("protected exam page",
                                                encoding="utf-8")
    if junk:
        for rel in [
            "docs/x.html", "templates/t.html", "editorial/reports/x.json",
            "scripts/x.py", "tests/x.py", "scratch/x.txt", "backups/x.zip",
            "methods/analyze.py", "content/pages/pages.json",
            "config/redirects.toml", "site.json", "wrangler.toml",
            "MASTER_PLAN.md", "AGENTS.md", "README.md", "LICENSE",
            ".git/config",
        ]:
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("junk", encoding="utf-8")


class BuildPackagingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ig-build-tests-"))
        self.root = self.tmp / "root"
        self.public = self.tmp / "public"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, **kw) -> dict:
        return buildmod.build(root=self.root, public=self.public, **kw)

    def test_build_creates_missing_public_parent_dirs(self) -> None:
        seed_root(self.root)
        self.public = self.tmp / "nested" / "deep" / "public"
        manifest = self.build()
        self.assertEqual(manifest["mode"], "fresh")
        self.assertTrue((self.public / "index.html").is_file())

    def test_fresh_build_packages_every_allowlisted_route(self) -> None:
        seed_root(self.root)
        manifest = self.build()
        self.assertEqual(manifest["mode"], "fresh")
        for rel in buildmod.ALLOWLIST_ROUTES:
            self.assertTrue((self.public / rel).is_file(),
                            f"missing route in output: {rel}")
        self.assertTrue((self.public / buildmod.MANIFEST_NAME).is_file())
        self.assertIn("assets/sample.txt",
                      {f["path"] for f in manifest["files"]})
        self.assertIn("claims/sample.txt",
                      {f["path"] for f in manifest["files"]})

    def test_search_index_required_and_packaged(self) -> None:
        seed_root(self.root)
        manifest = self.build()
        out = (self.public / "search-index.json")
        self.assertTrue(out.is_file())
        self.assertEqual(
            json.loads(out.read_text(encoding="utf-8")),
            [{"url": "/", "title": "Home", "text": "fixture"}])
        self.assertIn("search-index.json",
                      {f["path"] for f in manifest["files"]})

    def test_missing_search_index_fails_named(self) -> None:
        seed_root(self.root, missing={"search-index.json"})
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("search-index.json", str(ctx.exception))
        self.assertFalse(self.public.exists())

    def test_sitemap_and_routes_match_packaged_public_set(self) -> None:
        seed_root(self.root)
        noindex_routes = {"404.html",
                          "investigations/the-missing-variable/index.html"}
        alias_pages = {
            "trust/corrections/index.html": "/corrections/",
            "trust/methodology/index.html": "/methodology/",
        }
        for rel in buildmod.ALLOWLIST_ROUTES:
            page = self.root / rel
            route = route_for(rel)
            if rel == "investigations/the-missing-variable/index.html":
                page.write_text(page_fixture(
                    route, "https://www.insightgaps.com" + route,
                    robots='<meta name="robots" content="noindex, nofollow">'),
                    encoding="utf-8")
            elif rel in alias_pages:
                target = alias_pages[rel]
                page.write_text(page_fixture(
                    route, "https://www.insightgaps.com" + target,
                    robots='<meta name="robots" content="noindex, follow">'),
                    encoding="utf-8")
            else:
                page.write_text(page_fixture(
                    route, "https://www.insightgaps.com" + route),
                    encoding="utf-8")
        loc_routes = [rel for rel in buildmod.ALLOWLIST_ROUTES
                      if rel not in noindex_routes and rel not in alias_pages]
        locs = ["https://www.insightgaps.com" + route_for(rel)
                for rel in loc_routes]
        sitemap = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                   + "".join(f"<url><loc>{u}</loc></url>" for u in locs)
                   + "</urlset>")
        (self.root / "sitemap.xml").write_text(sitemap, encoding="utf-8")
        self.build()
        manifest = json.loads(
            (self.public / buildmod.MANIFEST_NAME).read_text(encoding="utf-8"))
        routes = manifest["allowlist"]["routes"]
        self.assertEqual(len(routes), len(set(routes)))
        for rel in routes:
            self.assertTrue((self.public / rel).is_file(), rel)
        validation = __import__("validate").run(
            self.public, canonical_base="https://www.insightgaps.com")
        self.assertEqual(validation.errors, [])

    def test_noindex_route_in_sitemap_errors(self) -> None:
        seed_root(self.root)
        page = self.root / "investigations" / "the-missing-variable" / "index.html"
        page.write_text(page_fixture(
            "/investigations/the-missing-variable/",
            "https://www.insightgaps.com/investigations/the-missing-variable/",
            robots='<meta name="robots" content="noindex, nofollow">'),
            encoding="utf-8")
        (self.root / "sitemap.xml").write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://www.insightgaps.com/investigations/"
            "the-missing-variable/</loc></url></urlset>", encoding="utf-8")
        self.build()
        validation = __import__("validate").run(
            self.public, canonical_base="https://www.insightgaps.com")
        self.assertTrue(any("noindex" in e for e in validation.errors),
                        validation.errors)

    def test_missing_allowlisted_content_fails_named(self) -> None:
        """RED-first contract: missing allowlisted source raises BuildError
        naming the path; no partial public/ is left behind."""
        seed_root(self.root, missing={"corrections/index.html"})
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("corrections/index.html", str(ctx.exception))
        self.assertFalse(self.public.exists(),
                         "public/ must not exist after a failed build")

    def test_missing_protected_tree_fails(self) -> None:
        seed_root(self.root, protected=False)
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("analysis/property-preservation", str(ctx.exception))

    def test_missing_preservation_tree_fails(self) -> None:
        seed_root(self.root)
        shutil.rmtree(self.root / "preservation")
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("preservation", str(ctx.exception))

    def test_source_and_private_dirs_never_packaged(self) -> None:
        seed_root(self.root)
        self.build()
        absent = [
            "docs", "templates", "editorial", "scripts", "tests", ".git",
            "scratch", "backups", "methods", "content", "config",
            "site.json", "wrangler.toml", "MASTER_PLAN.md",
            "AGENTS.md", "README.md", "LICENSE",
        ]
        for rel in absent:
            self.assertFalse((self.public / rel).exists(),
                             f"excluded path leaked: {rel}")
        self.assertFalse((self.public / "methods" / "analyze.py").exists(),
                         "methods/analyze.py must stay out unless "
                         "PUBLIC_SOURCE_FILES lists it")

    def test_no_data_exposure(self) -> None:
        seed_root(self.root)
        self.build()
        data_files = {p.relative_to(self.public).as_posix()
                      for p in (self.public / "data").rglob("*") if p.is_file()}
        self.assertEqual(data_files,
                         {f"data/{x}" for x in buildmod.PUBLIC_DATA_FILES})

    def test_approved_aggregate_files_only(self) -> None:
        seed_root(self.root)
        self.build()
        data_files = {p.relative_to(self.public).as_posix()
                      for p in (self.public / "data").rglob("*") if p.is_file()}
        self.assertEqual(data_files,
                         {f"data/{x}" for x in buildmod.PUBLIC_DATA_FILES})
        for rel in ("data/cases.json", "data/leads.json", "data/monthly.json",
                    "data/osm_schools.geojson",
                    "data/geo_verification_report.md",
                    "data/investigations.json"):
            self.assertFalse((self.public / rel).exists(), rel)

    def test_protected_tree_preserved_verbatim(self) -> None:
        seed_root(self.root)
        self.build()
        self.assertEqual(
            (self.public / "analysis/property-preservation/index.html").read_bytes(),
            PROTECTED_BYTES)
        self.assertEqual(
            (self.public / "analysis/property-preservation/os/sub/page.html")
            .read_text(encoding="utf-8"),
            "protected subpage")

    def test_preservation_tree_preserved_verbatim(self) -> None:
        seed_root(self.root)
        self.build()
        self.assertEqual((self.public / "preservation/index.html").read_bytes(),
                         PROTECTED_BYTES)
        self.assertEqual(
            (self.public / "preservation/exam/index.html")
            .read_text(encoding="utf-8"),
            "protected exam page")

    def test_cname_and_nojekyll_preserved(self) -> None:
        seed_root(self.root)
        self.build()
        self.assertEqual((self.public / "CNAME").read_bytes(),
                         b"www.insightgaps.com\n")
        self.assertTrue((self.public / ".nojekyll").is_file())
        self.assertEqual((self.public / ".nojekyll").read_bytes(), b"")

    def test_no_hosting_or_dns_files_written(self) -> None:
        seed_root(self.root)
        self.build()
        for rel in ("wrangler.toml", "wrangler.jsonc", "cloudflare-pages.toml",
                    "_redirects", "_headers"):
            self.assertFalse((self.public / rel).exists(),
                             f"hosting file written: {rel}")

    def test_unowned_existing_public_refused_and_untouched(self) -> None:
        seed_root(self.root)
        self.public.mkdir(parents=True)
        stray = self.public / "foreign.html"
        stray.write_text("foreign", encoding="utf-8")
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("not build-owned", str(ctx.exception))
        self.assertEqual(stray.read_text(encoding="utf-8"), "foreign",
                         "unowned public/ must never be modified")
        # A format-only manifest is not a valid ownership marker either.
        (self.public / buildmod.MANIFEST_NAME).write_text(
            '{"format": 1}', encoding="utf-8")
        with self.assertRaises(buildmod.BuildError):
            self.build()
        self.assertEqual(stray.read_text(encoding="utf-8"), "foreign")

    def test_owned_public_replaced_safely(self) -> None:
        seed_root(self.root)
        self.build()
        stale = self.public / "stale-old.html"
        stale.write_text("old", encoding="utf-8")
        manifest = self.build()
        self.assertEqual(manifest["mode"], "replace")
        self.assertFalse(stale.exists(),
                         "owned public/ must be replaced by the new build")
        self.assertTrue((self.public / "index.html").is_file())

    def test_incremental_never_deletes_and_reports_stale(self) -> None:
        seed_root(self.root)
        self.build()
        stale = self.public / "stale-old.html"
        stale.write_text("old", encoding="utf-8")
        manifest = self.build(incremental=True)
        self.assertEqual(manifest["mode"], "incremental")
        self.assertTrue(stale.exists(), "incremental build must never delete")
        self.assertEqual(stale.read_text(encoding="utf-8"), "old")
        self.assertIn("stale-old.html", manifest["stale"])
        self.assertTrue((self.public / "index.html").is_file())

    def test_manifest_hashes_match_output_bytes(self) -> None:
        seed_root(self.root)
        self.build()
        manifest = json.loads((self.public / buildmod.MANIFEST_NAME)
                              .read_text(encoding="utf-8"))
        for entry in manifest["files"]:
            data = (self.public / entry["path"]).read_bytes()
            self.assertEqual(entry["size"], len(data))
            self.assertEqual(entry["sha256"],
                             hashlib.sha256(data).hexdigest())

    def test_manifest_is_ownership_marker(self) -> None:
        seed_root(self.root)
        self.build()
        self.assertTrue(buildmod.is_owned(self.public))
        foreign = self.tmp / "foreign"
        foreign.mkdir()
        (foreign / "index.html").write_text("x", encoding="utf-8")
        self.assertFalse(buildmod.is_owned(foreign))
        (foreign / buildmod.MANIFEST_NAME).write_text(
            '{"format": 1}', encoding="utf-8")
        self.assertFalse(buildmod.is_owned(foreign),
                         "format-only manifest is not a valid marker")
        (foreign / buildmod.MANIFEST_NAME).write_text(
            '{"format": 1, "files": [], "mode": "fresh"}', encoding="utf-8")
        self.assertTrue(buildmod.is_owned(foreign))

    def test_build_output_is_repeatable(self) -> None:
        """Two builds produce identical file content (manifest aside)."""
        seed_root(self.root)
        self.build()
        first = {p.relative_to(self.public).as_posix(): p.read_bytes()
                 for p in self.public.rglob("*") if p.is_file()}
        self.build()
        second = {p.relative_to(self.public).as_posix(): p.read_bytes()
                  for p in self.public.rglob("*") if p.is_file()}
        self.assertEqual(set(first), set(second))
        for rel in first:
            if rel != buildmod.MANIFEST_NAME:
                self.assertEqual(first[rel], second[rel], rel)

    def test_root_source_never_deleted(self) -> None:
        seed_root(self.root)
        before = {p.relative_to(self.root).as_posix(): p.read_bytes()
                  for p in self.root.rglob("*") if p.is_file()}
        self.build()
        self.build()
        after = {p.relative_to(self.root).as_posix(): p.read_bytes()
                 for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(before, after,
                         "the source root must be byte-identical after builds")

    def test_conditional_route_packaged_when_present(self) -> None:
        seed_root(self.root)
        m = self.build()
        self.assertEqual(m["conditional_missing"], ["learn/index.html"])
        self.assertFalse((self.public / "learn" / "index.html").exists())
        learn = self.root / "learn" / "index.html"
        learn.parent.mkdir(parents=True, exist_ok=True)
        learn.write_text("<!doctype html><title>learn</title>",
                         encoding="utf-8")
        m2 = self.build()
        self.assertEqual(m2["conditional_missing"], [])
        self.assertTrue((self.public / "learn" / "index.html").is_file())

    def test_allowlist_file_duplicating_tree_refused(self) -> None:
        seed_root(self.root)
        old = list(buildmod.ALLOWLIST_FILES)
        try:
            buildmod.ALLOWLIST_FILES.append("assets/css/editorial-extra.css")
            with self.assertRaises(buildmod.BuildError) as ctx:
                self.build()
            self.assertIn("duplicates whole-tree entry", str(ctx.exception))
        finally:
            buildmod.ALLOWLIST_FILES[:] = old

    def test_methods_analyze_single_file_exception(self) -> None:
        seed_root(self.root)
        analyze = self.root / "methods" / "analyze.py"
        analyze.write_text("protected source", encoding="utf-8")
        self.build()
        self.assertFalse((self.public / "methods").exists(),
                         "methods/ must stay excluded by default")
        old = list(buildmod.PUBLIC_SOURCE_FILES)
        try:
            buildmod.PUBLIC_SOURCE_FILES[:] = ["methods/analyze.py"]
            self.build()
            self.assertEqual(
                (self.public / "methods" / "analyze.py").read_text(
                    encoding="utf-8"),
                "protected source",
                "analyze.py must be packaged verbatim when explicitly listed")
            buildmod.PUBLIC_SOURCE_FILES[:] = ["methods/other.py"]
            with self.assertRaises(buildmod.BuildError):
                self.build()
        finally:
            buildmod.PUBLIC_SOURCE_FILES[:] = old

    def test_symlink_escape_refused(self) -> None:
        seed_root(self.root)
        cases = self.root / "data" / "cases.json"
        cases.parent.mkdir(parents=True, exist_ok=True)
        cases.write_text("sensitive", encoding="utf-8")
        outside = self.tmp / "outside-secret.txt"
        outside.write_text("secret", encoding="utf-8")
        evil = self.root / "assets" / "css" / "evil.css"
        evil.parent.mkdir(parents=True, exist_ok=True)
        escape = self.root / "assets" / "css" / "escape.css"
        try:
            evil.symlink_to(cases)
            escape.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not permitted on this platform")
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("symlink", str(ctx.exception))
        self.assertFalse(self.public.exists())

    def test_symlink_guard_logic_without_real_symlinks(self) -> None:
        """The guard itself is exercised directly (no symlink privilege
        needed): escapes of the root and excluded trees are refused."""
        seed_root(self.root)
        outside = self.tmp / "outside-secret.txt"
        outside.write_text("secret", encoding="utf-8")

        class FakeLink:
            def __init__(self, target: Path) -> None:
                self._target = target

            def is_symlink(self) -> bool:
                return True

            def resolve(self) -> Path:
                return self._target

            def relative_to(self, other: Path) -> Path:
                return Path("assets/css/evil.css")

        with self.assertRaises(buildmod.BuildError) as ctx:
            buildmod._guard_symlink(self.root, FakeLink(outside))
        self.assertIn("escapes the source root", str(ctx.exception))
        with self.assertRaises(buildmod.BuildError) as ctx:
            buildmod._guard_symlink(self.root, FakeLink(self.root / "data" / "cases.json"))
        self.assertIn("excluded tree", str(ctx.exception))
        # A symlink to an allowlisted target is fine.
        buildmod._guard_symlink(self.root, FakeLink(self.root / "assets" / "sample.txt"))

    def test_protected_baseline_mismatch_fails(self) -> None:
        seed_root(self.root)
        base_dir = self.root / "docs" / "redesign" / "baseline"
        base_dir.mkdir(parents=True, exist_ok=True)
        (base_dir / "protected.json").write_text(json.dumps({
            "analysis/property-preservation/index.html": {
                "sha256": hashlib.sha256(b"wrong").hexdigest(),
                "tracked": True,
            }}), encoding="utf-8")
        with self.assertRaises(buildmod.BuildError) as ctx:
            self.build()
        self.assertIn("protected file hash changed", str(ctx.exception))
        self.assertFalse(self.public.exists())

    def test_protected_baseline_match_passes(self) -> None:
        seed_root(self.root)
        base_dir = self.root / "docs" / "redesign" / "baseline"
        base_dir.mkdir(parents=True, exist_ok=True)
        (base_dir / "protected.json").write_text(json.dumps({
            "analysis/property-preservation/index.html": {
                "sha256": hashlib.sha256(PROTECTED_BYTES).hexdigest(),
                "tracked": True,
            }}), encoding="utf-8")
        m = self.build()
        self.assertTrue(m["protected_baseline"])
        self.assertEqual(m["protected_baseline_checked"], 1)

    def test_output_dir_safety_refusals(self) -> None:
        seed_root(self.root)
        for bad in (self.root, self.tmp, self.root / "dist", Path.home()):
            with self.assertRaises(buildmod.BuildError):
                buildmod.build(root=self.root, public=bad)
        self.assertFalse((self.root / "dist").exists(),
                         "refused outputs must not be created")
        m = buildmod.build(root=self.root, public=self.root / "public")
        self.assertEqual(m["mode"], "fresh")

    def test_staging_base_selection(self) -> None:
        scratch = self.tmp / "hermes-scratch"
        scratch.mkdir()
        with mock.patch.dict(os.environ, {
                "LOCALAPPDATA": str(self.tmp / "no-hermes"),
                "TMPDIR": str(scratch)}):
            self.assertEqual(buildmod._staging_base(), scratch)
        with mock.patch.dict(os.environ, {
                "LOCALAPPDATA": str(self.tmp / "no-hermes"),
                "TMPDIR": str(self.tmp / "gone")}):
            self.assertIsNone(buildmod._staging_base())
        hermes = self.tmp / "hermes-local"
        (hermes / "hermes" / "cache" / "scratch").mkdir(parents=True)
        with mock.patch.dict(os.environ, {
                "LOCALAPPDATA": str(hermes),
                "TMPDIR": str(scratch)}):
            self.assertEqual(buildmod._staging_base(),
                             hermes / "hermes" / "cache" / "scratch")

    def test_build_succeeds_with_scratch_tmpdir(self) -> None:
        seed_root(self.root)
        scratch = self.tmp / "hermes-scratch"
        scratch.mkdir()
        with mock.patch.dict(os.environ, {
                "LOCALAPPDATA": str(self.tmp / "no-hermes"),
                "TMPDIR": str(scratch)}):
            m = self.build()
        self.assertEqual(m["mode"], "fresh")
        self.assertTrue((self.public / "index.html").is_file())


class SyncRootSafetyTests(unittest.TestCase):
    """sync_root must never clobber root source: default is a report/no-op,
    --clean refuses with a non-zero exit and deletes nothing."""

    def test_sync_default_reports_and_noops(self) -> None:
        code = syncmod.sync()
        self.assertEqual(code, 0)
        self.assertTrue((syncmod.ROOT / "MASTER_PLAN.md").is_file(),
                        "root source must remain intact")

    def test_clean_refused_without_deletion(self) -> None:
        before = sorted(p.name for p in syncmod.ROOT.iterdir())
        code = syncmod.clean()
        after = sorted(p.name for p in syncmod.ROOT.iterdir())
        self.assertNotEqual(code, 0, "--clean must refuse")
        self.assertEqual(before, after, "--clean must delete nothing")


if __name__ == "__main__":
    unittest.main(verbosity=2)
