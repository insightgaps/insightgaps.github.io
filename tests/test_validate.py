"""Validator fixture tests — stdlib unittest only.

Scoped contract: validation checks internal links (no blanket baselines —
broken /_pagefind/, /data/ and other references are errors), fragments
against actual target IDs, required metadata (title/canonical/description/
og:image, main landmark, h1), CSS url() references, the approved public
evidence datasets, the generated search index and sitemap rules (duplicates,
noindex absence, indexable managed coverage). Protected trees
(analysis/property-preservation, preservation) are excluded from content
validation. Trust alias routes are validated as explicit noindex aliases,
not warnings.

All fixtures are scratch trees. Nothing here reads or mutates repo-root
state (the old test mutated a corrections.log.jsonl that no longer exists —
the corrections page is plain HTML source now and is validated like any
other managed page).

Run: python tests/test_validate.py
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import validate as V  # noqa: E402

BASE = "https://www.insightgaps.com"

PAGE = """<!DOCTYPE html>
<html><head><title>T</title>
<meta name="description" content="d">
<link rel="canonical" href="{base}{route}">
<meta property="og:image" content="{base}/assets/img/og-default.jpg">
</head><body><main><h1>Fixture</h1>{body}</main></body></html>
"""

GOOD_DATA_JSON = ('[{"id":"A1","lat":23.7,"lon":90.4,"deaths":1,"injuries":2,'
                  '"bus_name":null,"bus_operator":null}]')
GOOD_CSV = "measure,value,source,notes\nWHO deaths,31578,WHO,note\n"
GOOD_INDEX = '[{"url":"/","title":"Home","text":"fixture"}]'


def page_for(route: str, body: str = "") -> str:
    return PAGE.format(base=BASE, route=route, body=body)


def alias_page(route: str, target_route: str, noindex: bool = True) -> str:
    html = page_for(route)
    html = html.replace(f'href="{BASE}{route}"', f'href="{BASE}{target_route}"')
    if noindex:
        html = html.replace(
            "<head>", '<head><meta name="robots" content="noindex, follow">')
    return html


def noindex_page(route: str) -> str:
    return page_for(route).replace(
        "<head>", '<head><meta name="robots" content="noindex, nofollow">')


def make_public(tmp: Path, files: dict[str, str],
                sitemap_locs: list[str] | None = None) -> Path:
    """files: output rel path -> text. Routes: 'index.html' = '/',
    'about/index.html' = '/about/'."""
    public = tmp / "public"
    shutil.rmtree(public, ignore_errors=True)  # fresh fixture each call
    for rel, text in files.items():
        p = public / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    if sitemap_locs is not None:
        (public / "sitemap.xml").write_text(
            '<?xml version="1.0"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{BASE}{loc}</loc></url>" for loc in sitemap_locs)
            + "</urlset>", encoding="utf-8")
    return public


class ValidateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="ig-validate-tests-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def validate(self, public: Path) -> V.Report:
        return V.run(public, canonical_base=BASE)

    # --- metadata: titles, canonical, description, og:image, main, h1 ---

    def test_clean_managed_page_passes(self) -> None:
        rep = self.validate(make_public(self.tmp, {"index.html": page_for("/")}))
        self.assertTrue(rep.ok, rep.errors)

    def test_broken_internal_link_errors(self) -> None:
        rep = self.validate(make_public(
            self.tmp, {"index.html": page_for("/", '<a href="/nope/">x</a>')}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("broken internal" in e for e in rep.errors),
                        rep.errors)

    def test_missing_meta_description_errors(self) -> None:
        html = page_for("/").replace('<meta name="description" content="d">', "")
        rep = self.validate(make_public(self.tmp, {"index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("description" in e for e in rep.errors), rep.errors)

    def test_wrong_title_count_errors(self) -> None:
        html = page_for("/") + "<title>second</title>"
        rep = self.validate(make_public(self.tmp, {"index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("title" in e for e in rep.errors), rep.errors)

    def test_canonical_mismatch_errors(self) -> None:
        html = page_for("/").replace(
            f'href="{BASE}/"', f'href="{BASE}/other/"')
        rep = self.validate(make_public(self.tmp, {"index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("canonical" in e for e in rep.errors), rep.errors)

    def test_relative_og_image_errors(self) -> None:
        html = page_for("/").replace(
            f'content="{BASE}/assets/img/og-default.jpg"',
            'content="/assets/img/og-default.jpg"')
        rep = self.validate(make_public(self.tmp, {"index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("og:image" in e for e in rep.errors), rep.errors)

    def test_missing_main_landmark_errors(self) -> None:
        html = page_for("/").replace("<main>", "").replace("</main>", "")
        rep = self.validate(make_public(self.tmp, {"index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("<main>" in e for e in rep.errors), rep.errors)

    def test_wrong_h1_count_errors(self) -> None:
        rep = self.validate(make_public(
            self.tmp, {"index.html": page_for("/") + "<h1>second</h1>"}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("<h1>" in e for e in rep.errors), rep.errors)
        html = page_for("/").replace("<h1>Fixture</h1>", "")
        rep = self.validate(make_public(self.tmp, {"index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("<h1>" in e for e in rep.errors), rep.errors)

    def test_leak_pattern_on_managed_page_errors(self) -> None:
        rep = self.validate(make_public(
            self.tmp, {"index.html": page_for("/", "Anik_OS reference")}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("leak pattern" in e for e in rep.errors), rep.errors)

    # --- internal links: no blanket baselines ---

    def test_pagefind_reference_is_an_error(self) -> None:
        html = page_for("/search/",
                        '<link rel="stylesheet" href="/_pagefind/pagefind-ui.css">'
                        '<script src="/_pagefind/pagefind-ui.js"></script>')
        rep = self.validate(make_public(self.tmp, {"search/index.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("broken internal" in e for e in rep.errors),
                        rep.errors)

    def test_approved_data_link_resolves(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/", '<a href="/data/BD-INV-001.csv">x</a>'),
            "data/BD-INV-001.csv": GOOD_CSV,
        }))
        self.assertTrue(rep.ok, rep.errors)

    def test_unapproved_data_link_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/", '<a href="/data/cases.json">x</a>'),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("broken internal" in e for e in rep.errors),
                        rep.errors)

    # --- fragments ---

    def test_fragment_to_existing_id_passes(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/", '<a href="/about/#team">x</a>'),
            "about/index.html": page_for("/about/", '<div id="team">t</div>'),
        }))
        self.assertTrue(rep.ok, rep.errors)

    def test_missing_fragment_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/", '<a href="/about/#team">x</a>'),
            "about/index.html": page_for("/about/"),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("fragment target missing" in e for e in rep.errors),
                        rep.errors)

    def test_same_page_fragment(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/", '<a href="#top">x</a><div id="top">t</div>'),
        }))
        self.assertTrue(rep.ok, rep.errors)
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/", '<a href="#top">x</a>'),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("fragment target missing" in e for e in rep.errors),
                        rep.errors)

    # --- protected trees ---

    def test_protected_trees_excluded_from_content_validation(self) -> None:
        garbage = ("<html><body><a href='/broken/'>x</a>"
                   "<a href='/also-broken/'>y</a> Anik_OS leak</body></html>")
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "analysis/property-preservation/index.html": garbage,
            "analysis/property-preservation/os/sub/index.html": garbage,
            "preservation/index.html": garbage,
            "preservation/exam/index.html": garbage,
        }))
        self.assertTrue(rep.ok, rep.errors)
        for w in rep.warnings:
            self.assertNotIn("property-preservation", w)
            self.assertNotIn("preservation", w)

    def test_unmanaged_html_warns_but_does_not_error(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "misc/extra.html": "<html><body><a href='/broken/'>x</a></body></html>",
        }))
        self.assertTrue(rep.ok, rep.errors)
        self.assertTrue(any("unmanaged" in w and "misc/extra.html" in w
                            for w in rep.warnings), rep.warnings)

    # --- trust alias routes ---

    def test_valid_trust_alias_passes_without_warnings(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "corrections/index.html": page_for("/corrections/"),
            "methodology/index.html": page_for("/methodology/"),
            "trust/corrections/index.html": alias_page(
                "/trust/corrections/", "/corrections/"),
            "trust/methodology/index.html": alias_page(
                "/trust/methodology/", "/methodology/"),
        }))
        self.assertTrue(rep.ok, rep.errors)
        self.assertEqual(rep.warnings, [])

    def test_alias_requires_noindex(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "corrections/index.html": page_for("/corrections/"),
            "trust/corrections/index.html": alias_page(
                "/trust/corrections/", "/corrections/", noindex=False),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("noindex" in e for e in rep.errors), rep.errors)

    def test_alias_wrong_canonical_target_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "corrections/index.html": page_for("/corrections/"),
            "trust/corrections/index.html": alias_page(
                "/trust/corrections/", "/methodology/"),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("alias canonical" in e for e in rep.errors),
                        rep.errors)

    def test_alias_target_route_missing_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "trust/corrections/index.html": alias_page(
                "/trust/corrections/", "/corrections/"),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("alias target route missing" in e for e in rep.errors),
                        rep.errors)

    # --- 404 ---

    def test_404_requires_self_canonical(self) -> None:
        rep = self.validate(make_public(
            self.tmp, {"404.html": page_for("/404.html")}))
        self.assertTrue(rep.ok, rep.errors)
        html = page_for("/404.html").replace(
            f'href="{BASE}/404.html"', "")
        rep = self.validate(make_public(self.tmp, {"404.html": html}))
        self.assertFalse(rep.ok)
        self.assertTrue(any("canonical" in e for e in rep.errors), rep.errors)

    # --- CSS url() references ---

    def test_css_url_reference_resolves(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "assets/css/main.css": 'body{background:url("../img/a.png")}',
            "assets/img/a.png": "png",
        }))
        self.assertTrue(rep.ok, rep.errors)

    def test_css_url_reference_missing_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "assets/css/main.css": 'body{background:url("../img/a.png")}',
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("CSS url() reference missing" in e
                            for e in rep.errors), rep.errors)

    def test_inline_style_url_checked(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for(
                "/", "<style>body{background:url('/assets/img/bg.jpg')}</style>"),
            "assets/img/bg.jpg": "jpg",
        }))
        self.assertTrue(rep.ok, rep.errors)
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for(
                "/", "<style>body{background:url('/assets/img/bg.jpg')}</style>"),
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("CSS url() reference missing" in e
                            for e in rep.errors), rep.errors)

    # --- sitemap rules ---

    def test_sitemap_loc_missing_from_output_errors(self) -> None:
        rep = self.validate(make_public(
            self.tmp, {"index.html": page_for("/")},
            sitemap_locs=["/", "/ghost/"]))
        self.assertFalse(rep.ok)
        self.assertTrue(any("sitemap" in e and "/ghost/" in e for e in rep.errors),
                        rep.errors)

    def test_indexable_managed_route_missing_from_sitemap_errors(self) -> None:
        rep = self.validate(make_public(
            self.tmp,
            {"index.html": page_for("/"), "about/index.html": page_for("/about/")},
            sitemap_locs=["/"]))
        self.assertFalse(rep.ok)
        self.assertTrue(any("sitemap" in e and "/about/" in e for e in rep.errors),
                        rep.errors)

    def test_noindex_page_may_be_absent_from_sitemap(self) -> None:
        rep = self.validate(make_public(
            self.tmp,
            {"index.html": page_for("/"),
             "investigations/the-missing-variable/index.html":
                 noindex_page("/investigations/the-missing-variable/")},
            sitemap_locs=["/"]))
        self.assertTrue(rep.ok, rep.errors)

    def test_noindex_managed_page_in_sitemap_errors(self) -> None:
        rep = self.validate(make_public(
            self.tmp,
            {"index.html": page_for("/"),
             "investigations/the-missing-variable/index.html":
                 noindex_page("/investigations/the-missing-variable/")},
            sitemap_locs=["/", "/investigations/the-missing-variable/"]))
        self.assertFalse(rep.ok)
        self.assertTrue(any("noindex" in e for e in rep.errors), rep.errors)

    def test_sitemap_duplicate_urls_error(self) -> None:
        rep = self.validate(make_public(
            self.tmp, {"index.html": page_for("/")}, sitemap_locs=["/", "/"]))
        self.assertFalse(rep.ok)
        self.assertTrue(any("duplicate" in e for e in rep.errors), rep.errors)

    def test_sitemap_non_canonical_host_errors(self) -> None:
        public = make_public(self.tmp, {"index.html": page_for("/")})
        (public / "sitemap.xml").write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"<url><loc>{BASE}/</loc></url>"
            "<url><loc>https://evil.example.com/about/</loc></url></urlset>",
            encoding="utf-8")
        rep = self.validate(public)
        self.assertFalse(rep.ok)
        self.assertTrue(any("non-canonical host" in e for e in rep.errors),
                        rep.errors)

    # --- generated search index ---

    def test_search_index_valid_passes(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "search-index.json": GOOD_INDEX,
        }))
        self.assertTrue(rep.ok, rep.errors)

    def test_search_index_broken_url_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "search-index.json": '[{"url":"/nope/","title":"x","text":"y"}]',
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("url missing from output" in e for e in rep.errors),
                        rep.errors)

    def test_search_index_noindex_target_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "investigations/the-missing-variable/index.html":
                noindex_page("/investigations/the-missing-variable/"),
            "search-index.json": '[{"url":"/investigations/the-missing-variable/",'
                                  '"title":"x","text":"y"}]',
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("noindex" in e for e in rep.errors), rep.errors)

    def test_search_index_malformed_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "search-index.json": "{not json",
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("search-index" in e for e in rep.errors), rep.errors)

    def test_search_index_empty_errors(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "search-index.json": "[]",
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("search-index" in e for e in rep.errors), rep.errors)

    # --- approved public evidence data ---

    def test_public_data_integrity_passes(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "data/blood_routes_accidents.json": GOOD_DATA_JSON,
            "data/BD-INV-001.csv": GOOD_CSV,
        }))
        self.assertTrue(rep.ok, rep.errors)

    def test_bus_name_leak_in_data_errors(self) -> None:
        bad = GOOD_DATA_JSON.replace('"bus_name":null', '"bus_name":"Client A"')
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "data/blood_routes_accidents.json": bad,
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("bus_name" in e for e in rep.errors), rep.errors)

    def test_bad_coordinates_errors(self) -> None:
        bad = GOOD_DATA_JSON.replace('"lat":23.7', '"lat":120')
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "data/blood_routes_accidents.json": bad,
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("latitude" in e for e in rep.errors), rep.errors)

    def test_bad_csv_row_errors(self) -> None:
        bad = GOOD_CSV + "short-row\n"
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "data/BD-INV-001.csv": bad,
        }))
        self.assertFalse(rep.ok)
        self.assertTrue(any("fields" in e for e in rep.errors), rep.errors)

    def test_csv_excess_fields_warns_not_errors(self) -> None:
        extra = GOOD_CSV + "Raw rows,47680,DOI,47,680 rows x 31 columns\n"
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "data/BD-INV-001.csv": extra,
        }))
        self.assertTrue(rep.ok, rep.errors)
        self.assertTrue(any("unquoted commas" in w for w in rep.warnings),
                        rep.warnings)

    # --- conditional learn route ---

    def test_learn_route_validated_when_present(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "learn/index.html": page_for("/learn/"),
        }))
        self.assertTrue(rep.ok, rep.errors)
        rep = self.validate(make_public(
            self.tmp,
            {"index.html": page_for("/"), "learn/index.html": page_for("/learn/")},
            sitemap_locs=["/"]))
        self.assertFalse(rep.ok)
        self.assertTrue(any("sitemap" in e and "/learn/" in e for e in rep.errors),
                        rep.errors)

    # --- misc ---

    def test_corrections_page_is_plain_html_source(self) -> None:
        rep = self.validate(make_public(self.tmp, {
            "index.html": page_for("/"),
            "corrections/index.html": page_for("/corrections/",
                                               '<a href="/">home</a>'),
        }))
        self.assertTrue(rep.ok, rep.errors)

    def test_validation_never_requires_repo_root_state(self) -> None:
        rep = self.validate(make_public(self.tmp, {"index.html": page_for("/")}))
        self.assertTrue(rep.ok, rep.errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
