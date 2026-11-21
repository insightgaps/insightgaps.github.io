"""Acceptance tests for the shared redesign shell over editorial/support/legacy routes.

Contract (parent task):
- Deterministic Jinja shell from one-time source snapshots under editorial/support-source
  (repeated runs must never double-wrap).
- Preserve exact original main text, ids, headings, corrections, dates and dataset caveats.
- Render exactly the allowed output set, never primary reports or protected trees.
- Trust aliases stay noindex,follow; legacy 9 variants stay noindex,follow with a notice
  linking the current report; 404 gets self-canonical + noindex,follow.
- Contact: real mailto, honest channel limitation, no backend/form/send actions.
- Methodology policy text untouched; dated local-preview review note added outside it.
- AI-use page: accurate local-preview disclosure + original policy labelled historical.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys_path_scripts = str(ROOT / "scripts")
SCRATCH_NATIVE = Path(os.environ.get("TMPDIR") or
                      Path.home() / "AppData" / "Local" / "hermes" / "cache" / "scratch")

ALLOWED_OUTPUTS = {
    "about/index.html",
    "contact/index.html",
    "evidence/index.html",
    "methodology/index.html",
    "corrections/index.html",
    "trust/ai-use/index.html",
    "trust/corrections/index.html",
    "trust/methodology/index.html",
    "privacy/index.html",
    "in-progress/index.html",
    "404.html",
    "investigations/blood-routes/evidence/index.html",
    "investigations/the-impunity-machine/evidence/index.html",
    "investigations/the-lead-belt/evidence/index.html",
    "investigations/the-impunity-machine/detailed/index.html",
    "investigations/the-impunity-machine/methodology/index.html",
    "investigations/the-impunity-machine/tracker/index.html",
    "investigations/the-lead-belt/methodology/index.html",
    "investigations/blood-routes-best/index.html",
    "investigations/blood-routes-story/index.html",
    "investigations/blood-routes-v2/index.html",
    "investigations/the-impunity-machine-best/index.html",
    "investigations/the-impunity-machine-v2/index.html",
    "investigations/the-lead-belt-best/index.html",
    "investigations/the-lead-belt-v2/index.html",
}
PRIMARY_AND_RESERVED = {
    "index.html",
    "investigations/index.html",
    "archive/index.html",
    "analysis/index.html",
    "search/index.html",
    "investigations/blood-routes/index.html",
    "investigations/the-impunity-machine/index.html",
    "investigations/the-lead-belt/index.html",
    "investigations/the-missing-variable/index.html",
}
PROTECTED_PREFIXES = ("analysis/", "preservation/", "property-preservation/",
                      "data/", "claims/", "methods/")
LEGACY_ROUTES = {
    "investigations/blood-routes-best/index.html": "/investigations/blood-routes/",
    "investigations/blood-routes-story/index.html": "/investigations/blood-routes/",
    "investigations/blood-routes-v2/index.html": "/investigations/blood-routes/",
    "investigations/the-impunity-machine-best/index.html": "/investigations/the-impunity-machine/",
    "investigations/the-impunity-machine-v2/index.html": "/investigations/the-impunity-machine/",
    "investigations/the-impunity-machine/detailed/index.html": "/investigations/the-impunity-machine/",
    "investigations/the-impunity-machine/tracker/index.html": "/investigations/the-impunity-machine/",
    "investigations/the-lead-belt-best/index.html": "/investigations/the-lead-belt/",
    "investigations/the-lead-belt-v2/index.html": "/investigations/the-lead-belt/",
}
ALIAS_ROUTES = {
    "trust/corrections/index.html": "corrections/index.html",
    "trust/methodology/index.html": "methodology/index.html",
}
# Sentences that must survive from the original pages verbatim (sentinels).
PRESERVED_SENTINELS = {
    "corrections/index.html": [
        "Append-Only Integrity", "C-005", "C-001", "2026-06-08", "41.56%",
        "Mathematical Specificity",
    ],
    "methodology/index.html": [
        "Ten Core Methodological Rules",
        "strictly barred from originating claims, drawing causal conclusions, "
        "or generating editorial narrative",
        "Denominator Integrity",
    ],
    "about/index.html": ["Zero Grant Interference", "Evidence Before Narrative", "Public Data Only"],
    "evidence/index.html": ["Evidence and data"],
    "investigations/blood-routes/evidence/index.html": [
        "2,331 unique accidents", "IMG 2467", "47,680 rows",
    ],
    "investigations/the-impunity-machine/evidence/index.html": ["Evidence Appendix"],
    "investigations/the-lead-belt/evidence/index.html": ["Evidence Appendix"],
    "investigations/the-impunity-machine/detailed/index.html": ["Detailed report"],
    "investigations/the-impunity-machine/tracker/index.html": ["Tracker"],
    "privacy/index.html": ["Effective date: 15 November 2026.", "single-operator tool"],
    "in-progress/index.html": ["BD-INV-004", "no findings yet"],
    "404.html": ["This page does not exist, or it has moved."],
    "investigations/blood-routes-best/index.html": ["Claims 7/7"],
    "investigations/blood-routes-story/index.html": ["Blood Routes, A Story"],
    "investigations/blood-routes-v2/index.html": ["BD-INV-001"],
    "investigations/the-impunity-machine-best/index.html": ["Claims 8/8"],
    "investigations/the-impunity-machine-v2/index.html": ["The Impunity Machine, A Story"],
    "investigations/the-lead-belt-best/index.html": ["294 lead-contaminated sites"],
    "investigations/the-lead-belt-v2/index.html": ["The Lead Belt — A Story"],
}
AIUSE_ORIGINAL_BULLETS = [
    "AI is used to <strong>audit</strong>",
    "AI is <strong>not</strong> used to originate a claim",
    "A human editor is responsible for every published word and number",
    "Unpublished notes, source identities, and embargoed findings are never put into a hosted AI tool",
    "that report's evidence panel says so",
]


def _load_render_support():
    spec = importlib.util.spec_from_file_location(
        "render_support", ROOT / "scripts" / "render_support.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SupportRendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renderer = _load_render_support()
        cls.tmp = Path(tempfile.mkdtemp(prefix="support-out-", dir=str(SCRATCH_NATIVE)))
        cls.out_dir = cls.tmp / "site"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        shutil.rmtree(self.out_dir, ignore_errors=True)

    # ---- render surface -------------------------------------------------
    def test_all_allowed_paths_rendered_exactly_once(self):
        written = self.renderer.render_all(self.out_dir)
        rel = {str(p.relative_to(self.out_dir)).replace("\\", "/") for p in written}
        self.assertEqual(rel, ALLOWED_OUTPUTS)
        self.assertEqual(len(written), len(ALLOWED_OUTPUTS))
        # every written path sits inside the allowed set and the temp tree holds no extras
        on_disk = {
            str(p.relative_to(self.out_dir)).replace("\\", "/")
            for p in self.out_dir.rglob("*") if p.is_file()
        }
        self.assertEqual(on_disk, ALLOWED_OUTPUTS)

    def test_no_primary_or_protected_output(self):
        written = self.renderer.render_all(self.out_dir)
        rel = {str(p.relative_to(self.out_dir)).replace("\\", "/") for p in written}
        self.assertTrue(rel.isdisjoint(PRIMARY_AND_RESERVED))
        for path in rel:
            self.assertFalse(path.startswith(PROTECTED_PREFIXES), path)

    def test_renderer_refuses_non_allowed_targets(self):
        for bad in sorted(PRIMARY_AND_RESERVED) + [
            "analysis/property-preservation/x/index.html",
            "data/something.html",
            "claims/BD-INV-001.html",
            "methods/x.html",
            "preservation/x.html",
            "scratch/whatever.html",
        ]:
            with self.assertRaises(self.renderer.RenderError, msg=bad):
                self.renderer.render_route(bad, root=ROOT)

    def test_render_is_deterministic_and_idempotent(self):
        first = self.renderer.render_all(self.out_dir)
        hashes_1 = {str(p.relative_to(self.out_dir)): p.read_bytes()
                    for p in first}
        second = self.renderer.render_all(self.out_dir)
        hashes_2 = {str(p.relative_to(self.out_dir)): p.read_bytes()
                    for p in second}
        self.assertEqual(hashes_1, hashes_2)
        # rendering in-memory twice is byte-identical too
        html_a = self.renderer.render_route("about/index.html", root=ROOT)
        html_b = self.renderer.render_route("about/index.html", root=ROOT)
        self.assertEqual(html_a, html_b)

    # ---- content preservation ------------------------------------------
    def test_original_main_content_preserved_for_every_route(self):
        manifest = self.renderer.load_manifest()
        for route in sorted(ALLOWED_OUTPUTS):
            entry = manifest["routes"][route]
            fragment = self.renderer.load_fragment(entry["fragment"])
            html = self.renderer.render_route(route, root=ROOT)
            self.assertIn(fragment, html, f"fragment missing from {route}")
            for sentinel in PRESERVED_SENTINELS.get(route, []):
                self.assertIn(sentinel, html, f"{sentinel!r} missing from {route}")

    def test_snapshot_guard_prevents_double_wrap(self):
        html = self.renderer.render_route("about/index.html", root=ROOT)
        self.assertIn("editorial-header", html)
        with self.assertRaises(self.renderer.DoubleWrapError):
            self.renderer.extract_main(html)

    # ---- shell ----------------------------------------------------------
    def test_shared_shell_on_every_output(self):
        for route in sorted(ALLOWED_OUTPUTS):
            html = self.renderer.render_route(route, root=ROOT)
            self.assertIn('class="editorial support-page"', html, route)
            self.assertIn('id="main-content"', html, route)
            self.assertEqual(html.count('class="skip-link"'), 1, f"skip link not deduped in {route}")
            for css in ("/assets/css/style.css", "/assets/css/editorial.css",
                        "/assets/css/editorial-extra.css"):
                self.assertIn(css, html, f"{css} missing from {route}")
            for link in ("/investigations/", "/evidence/", "/analysis/", "/archive/",
                         "/about/", "/learn/", "/methodology/", "/corrections/", "/search/"):
                self.assertIn(f'href="{link}"', html, f"nav link {link} missing from {route}")
            for footer_link in ("/privacy/", "/trust/ai-use/", "/contact/", "/feed.xml"):
                self.assertIn(f'href="{footer_link}"', html, f"footer link {footer_link} missing from {route}")

    def test_h1_counts_match_originals(self):
        manifest = self.renderer.load_manifest()
        for route in sorted(ALLOWED_OUTPUTS):
            entry = manifest["routes"][route]
            html = self.renderer.render_route(route, root=ROOT)
            expected_h1 = entry["h1_count"]
            if expected_h1 == 0 and entry["kind"] == "legacy":
                expected_h1 = 1  # the shell supplies a title for malformed legacy HTML
            self.assertEqual(html.count("<h1"), expected_h1, route)

    def test_zero_h1_legacy_page_gets_accessible_shell_heading(self):
        html = self.renderer.render_route(
            "investigations/the-lead-belt-best/index.html", root=ROOT)
        self.assertEqual(html.count("<h1"), 1)
        self.assertIn("The Lead Belt", html)

    # ---- trust aliases ---------------------------------------------------
    def test_trust_aliases_noindex_and_same_body(self):
        manifest = self.renderer.load_manifest()
        for alias, canonical_route in ALIAS_ROUTES.items():
            html = self.renderer.render_route(alias, root=ROOT)
            self.assertIn('name="robots" content="noindex, follow"', html, alias)
            canonical_page = self.renderer.render_route(canonical_route, root=ROOT)
            self.assertNotIn('name="robots" content="noindex', canonical_page, canonical_route)
            alias_fragment = self.renderer.load_fragment(manifest["routes"][alias]["fragment"])
            canonical_fragment = self.renderer.load_fragment(
                manifest["routes"][canonical_route]["fragment"])
            self.assertEqual(alias_fragment, canonical_fragment,
                             f"{alias} body diverged from canonical page")
            # canonical tag points at the root canonical page
            target = "https://www.insightgaps.com/" + canonical_route.replace("index.html", "")
            self.assertIn(f'<link rel="canonical" href="{target}">', html, alias)

    # ---- legacy variants --------------------------------------------------
    def test_legacy_variants_noindex_notice_and_current_link(self):
        manifest = self.renderer.load_manifest()
        for route, current in LEGACY_ROUTES.items():
            html = self.renderer.render_route(route, root=ROOT)
            self.assertIn('name="robots" content="noindex, follow"', html, route)
            self.assertIn('class="legacy-notice"', html, route)
            self.assertIn(f'href="{current}"', html, route)
            self.assertIn("preserved for the record", html, route)
            fragment = self.renderer.load_fragment(manifest["routes"][route]["fragment"])
            self.assertIn(fragment, html, f"legacy body missing from {route}")

    # ---- 404 ---------------------------------------------------------------
    def test_404_self_canonical_and_noindex_follow(self):
        html = self.renderer.render_route("404.html", root=ROOT)
        self.assertIn('name="robots" content="noindex, follow"', html)
        self.assertIn('<link rel="canonical" href="https://www.insightgaps.com/404.html">', html)
        self.assertIn("This page does not exist, or it has moved.", html)

    # ---- contact -------------------------------------------------------------
    def test_contact_mailto_honest_channels_no_form(self):
        html = self.renderer.render_route("contact/index.html", root=ROOT)
        self.assertIn('<a href="mailto:insightgaps@gmail.com">insightgaps@gmail.com</a>', html)
        self.assertIn("No secure dropbox is offered on this site.", html)
        self.assertIn("Do not send sensitive identifying information through ordinary email.", html)
        self.assertNotIn("no domain email address is published in this draft", html)
        self.assertNotIn("<form", html)
        self.assertNotIn('method="post"', html)

    def test_no_backend_form_or_send_action_anywhere(self):
        for route in sorted(ALLOWED_OUTPUTS):
            html = self.renderer.render_route(route, root=ROOT)
            for forbidden in ("<form", "method=\"post\"", "action=\"https", "formspree",
                              "netlify.com/forms", "fetch("):
                self.assertNotIn(forbidden, html, f"{forbidden} in {route}")

    # ---- methodology / AI use -----------------------------------------------
    def test_methodology_policy_untouched_with_dated_review_note(self):
        html = self.renderer.render_route("methodology/index.html", root=ROOT)
        self.assertIn('class="review-note"', html)
        self.assertIn("human editorial review", html)
        self.assertIn("labelled", html)
        self.assertIn("strictly barred from originating claims", html)
        # the review note must come after the preserved policy content
        policy_pos = html.index("Ten Core Methodological Rules")
        note_pos = html.index('class="review-note"')
        self.assertGreater(note_pos, policy_pos)

    def test_ai_use_disclosure_and_historical_label(self):
        html = self.renderer.render_route("trust/ai-use/index.html", root=ROOT)
        self.assertIn("Local preview disclosure", html)
        self.assertIn("Historical policy statement", html)
        self.assertIn("preserved unchanged", html)
        for bullet in AIUSE_ORIGINAL_BULLETS:
            self.assertIn(bullet, html, bullet)
        # disclosure note precedes the historical statement
        self.assertLess(html.index("Local preview disclosure"),
                        html.index("Historical policy statement"))

    # ---- live outputs exist on disk -----------------------------------------
    def test_live_outputs_on_disk_match_renderer(self):
        manifest = self.renderer.load_manifest()
        for route in sorted(ALLOWED_OUTPUTS):
            target = ROOT / route
            self.assertTrue(target.is_file(), f"missing on disk: {route}")
            on_disk = target.read_text(encoding="utf-8")
            fragment = self.renderer.load_fragment(manifest["routes"][route]["fragment"])
            self.assertIn(fragment, on_disk, f"on-disk {route} lacks its preserved body")
            self.assertIn('class="editorial support-page"', on_disk, route)


if __name__ == "__main__":
    unittest.main()
