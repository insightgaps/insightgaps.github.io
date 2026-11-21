"""Acceptance tests for the local static search: index builder, client search and page.

Runs with plain unittest: `python tests/test_search.py` (repo root on sys.path).
JS behavior tests execute assets/js/search.js under Node in this environment.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path.home() / "AppData/Local/hermes/cache/scratch"
SEARCH_JS = ROOT / "assets/js/search.js"

sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "docs" / "redesign" / "tools"))

import build_search  # noqa: E402


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Fixtures (HTML)
# ---------------------------------------------------------------------------

SIMPLE_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title></head>
<body><main>{body}</main></body></html>"""

CHROME_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Exclusions</title></head>
<body>
<header class="site-header">CHROME</header>
<main>
<h1>Heading</h1>
<nav>MENU</nav>
<p class="source-note"><strong>Evidence note:</strong> INTERNAL</p>
<div class="review-issues"><ul><li>REVIEWSECRET</li></ul></div>
<div class="reader-controls"><button>Reading mode</button></div>
<p>Body paragraph one.</p>
<p>Body paragraph two.</p>
</main>
<footer>FOOTNOTE</footer>
</body></html>"""

NOINDEX_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="robots" content="noindex, nofollow"><title>Draft</title></head>
<body><main><p>Draft text that must never be indexed.</p></main></body></html>"""


class _Fixture:
    def __init__(self, testcase: unittest.TestCase):
        self.root = Path(tempfile.mkdtemp(prefix="searchfix_", dir=SCRATCH))
        testcase.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))

    def page(self, rel: str, html: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8", newline="\n")
        return path

    def out(self) -> Path:
        return self.root / "search-index.json"


def _build_real(testcase: unittest.TestCase):
    fixture = _Fixture(testcase)
    return build_search.build(ROOT, fixture.out()), fixture


# ---------------------------------------------------------------------------
# Index builder tests
# ---------------------------------------------------------------------------

class IndexBuilderTests(unittest.TestCase):
    def test_01_index_records_match_approved_route_count(self):
        (target, records), _fixture = _build_real(self)
        # Two allowlisted legacy alternates carry their own noindex robots
        # meta and must be skipped; verified against the source files here
        # so the expected count stays grounded, not assumed.
        noindex_urls = set()
        for url, rel in build_search.ROUTES:
            source = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
            if re.search(r'<meta[^>]*name="robots"[^>]*content="[^"]*noindex', source, re.I):
                noindex_urls.add(url)
        self.assertEqual(noindex_urls, {
            "/investigations/the-impunity-machine/tracker/",
            "/investigations/the-impunity-machine/detailed/",
        })
        expected = {url for url, _rel in build_search.ROUTES} - noindex_urls
        self.assertEqual(len(records), len(expected))
        self.assertEqual({r["url"] for r in records}, expected)
        for record in records:
            for key in ("url", "title", "text", "paragraphs"):
                self.assertIn(key, record)
            self.assertTrue(record["text"].strip())
        self.assertTrue(target.is_file())

    def test_02_index_json_roundtrips_and_ends_with_real_newline(self):
        (target, records), _fixture = _build_real(self)
        raw = target.read_text(encoding="utf-8")
        self.assertEqual(json.loads(raw), records)
        canonical = json.dumps(records, ensure_ascii=False, separators=(",", ":")) + "\n"
        self.assertEqual(raw, canonical)
        self.assertTrue(raw.endswith("\n"))
        self.assertNotEqual(raw[-2:], "\\n")  # regression: literal backslash-n at EOF

    def test_03_whitespace_is_collapsed_to_single_spaces(self):
        fixture = _Fixture(self)
        fixture.page("a/index.html", SIMPLE_PAGE.format(
            title="T", body="<p>a\tb\n\n  c   d</p>"))
        _, records = build_search.build(fixture.root, fixture.out(),
                                        routes=[("/a/", "a/index.html")])
        record = records[0]
        self.assertEqual(record["text"], "a b c d")
        self.assertEqual(record["paragraphs"], ["a b c d"])
        self.assertNotIn("  ", record["text"])
        self.assertNotIn("\t", record["text"])
        self.assertNotIn("\n", record["text"])

    def test_04_nav_footer_review_and_source_notes_are_excluded(self):
        fixture = _Fixture(self)
        fixture.page("a/index.html", CHROME_PAGE)
        _, records = build_search.build(fixture.root, fixture.out(),
                                        routes=[("/a/", "a/index.html")])
        record = records[0]
        self.assertEqual(record["paragraphs"],
                         ["Heading", "Body paragraph one.", "Body paragraph two."])
        self.assertEqual(record["text"],
                         "Heading Body paragraph one. Body paragraph two.")
        for forbidden in ("CHROME", "MENU", "INTERNAL", "REVIEWSECRET",
                          "Reading mode", "FOOTNOTE", "Evidence note"):
            self.assertNotIn(forbidden, record["text"])

    def test_05_noindex_documents_are_skipped(self):
        fixture = _Fixture(self)
        fixture.page("a/index.html", SIMPLE_PAGE.format(title="Public", body="<p>Public text.</p>"))
        fixture.page("b/index.html", NOINDEX_PAGE)
        _, records = build_search.build(
            fixture.root, fixture.out(),
            routes=[("/a/", "a/index.html"), ("/b/", "b/index.html")])
        self.assertEqual([r["url"] for r in records], ["/a/"])
        self.assertIsNone(build_search.parse_page(fixture.root / "b/index.html"))

    def test_06_missing_route_file_raises(self):
        fixture = _Fixture(self)
        with self.assertRaises(FileNotFoundError):
            build_search.build(fixture.root, fixture.out(),
                               routes=[("/a/", "a/index.html")])

    def test_07_title_is_captured_and_body_text_is_not_truncated(self):
        long = ("word " * 12000).strip()  # 59,999 chars > old 50,000 cap
        fixture = _Fixture(self)
        fixture.page("a/index.html",
                     SIMPLE_PAGE.format(title="Fixture Title", body=f"<p>{long}</p>"))
        _, records = build_search.build(fixture.root, fixture.out(),
                                        routes=[("/a/", "a/index.html")])
        record = records[0]
        self.assertEqual(record["title"], "Fixture Title")
        self.assertEqual(record["text"], long)
        self.assertGreater(len(record["text"]), 50000)
        self.assertEqual(record["paragraphs"], [long])

    def test_09_public_methodology_caveat_prose_is_kept(self):
        (_target, records), _fixture = _build_real(self)
        by_url = {r["url"]: r for r in records}
        record = by_url["/investigations/the-lead-belt/methodology/"]
        self.assertIn("osm_schools.geojson", record["text"])

    def test_10_known_report_title_and_phrase_are_indexed(self):
        (_target, records), _fixture = _build_real(self)
        by_url = {r["url"]: r for r in records}
        report = by_url["/investigations/blood-routes/"]
        self.assertIn("Blood Routes", report["title"])
        html = (ROOT / "investigations/blood-routes/index.html").read_text(encoding="utf-8")
        match = re.search(r"<p>([^<>]{40,})</p>", html)
        self.assertIsNotNone(match, "expected a bare <p> of at least 40 chars in the report")
        phrase = " ".join(match.group(1).split())
        self.assertIn(phrase, report["text"])

    def test_unavailable_master_filenames_are_redacted_but_public_caveats_remain(self):
        (_target, records), _fixture = _build_real(self)
        by_url = {r["url"]: r for r in records}
        methodology = by_url["/investigations/the-lead-belt/methodology/"]["text"]
        evidence = by_url["/evidence/"]["text"]
        for filename in build_search._SEARCH_REDACTIONS:
            self.assertNotIn(filename, methodology)
            self.assertNotIn(filename, evidence)
        self.assertIn("master dataset v5", methodology.lower())
        self.assertIn("osm_schools.geojson", methodology)


# ---------------------------------------------------------------------------
# Client search behavior (Node)
# ---------------------------------------------------------------------------

FAKE_DOC_JS = """
function fakeNode(tag) {
  const node = {
    tag, children: [], attrs: {}, _text: '', hidden: false, value: '',
    firstChild: null, parent: null,
    setAttribute(k, v) { this.attrs[k] = String(v); },
    appendChild(c) { c.parent = this; this.children.push(c); this.firstChild = this.children[0] || null; return c; },
    removeChild(c) { this.children = this.children.filter(x => x !== c); this.firstChild = this.children[0] || null; },
    addEventListener(type, fn) { (this._handlers = this._handlers || {})[type] = (this._handlers[type] || []).concat(fn); },
    dispatch(type, event) { const hs = (this._handlers || {})[type] || []; hs.forEach(fn => fn(event || { preventDefault() {} })); },
    get textContent() { return this._text + this.children.map(c => c.textContent).join(''); },
    set textContent(v) { this._text = String(v); this.children = []; this.firstChild = null; },
  };
  return node;
}
function fakeDoc() {
  const byId = {};
  return {
    createElement(tag) { return fakeNode(tag); },
    getElementById(id) { return byId[id] || (byId[id] = fakeNode('div')); },
  };
}
function walkTags(node, out) {
  out = out || [];
  (node.children || []).forEach(c => { out.push(c.tag); walkTags(c, out); });
  return out;
}
async function settle() { await new Promise(r => setTimeout(r, 0)); await new Promise(r => setTimeout(r, 0)); }
"""


class SearchJsTests(unittest.TestCase):
    def _run_node(self, code: str) -> subprocess.CompletedProcess:
        self.assertTrue(SEARCH_JS.is_file(), f"{SEARCH_JS} missing")
        code = code.replace("__SEARCH_JS__", json.dumps(str(SEARCH_JS)))
        script = SCRATCH / f"search_js_{os.getpid()}_{self._testMethodName}.cjs"
        script.write_text(code, encoding="utf-8")
        self.addCleanup(lambda: script.unlink(missing_ok=True))
        return subprocess.run(["node", str(script)], capture_output=True,
                              text=True, timeout=60)

    def _node_ok(self, code: str) -> str:
        proc = self._run_node(code)
        self.assertEqual(proc.returncode, 0, f"node failed: {proc.stderr}")
        return proc.stdout

    def test_11_matches_known_titles_and_phrases_case_insensitively(self):
        self._node_ok("""
const lib = require(__SEARCH_JS__);
const assert = require('assert');
const records = [
  {url:'/a/', title:'Blood Routes | Insight Gaps Bureau',
   text:'Bangladesh road deaths and competing counting systems.',
   paragraphs:['Bangladesh road deaths and competing counting systems.']},
  {url:'/b/', title:'The Lead Belt | Insight Gaps Bureau',
   text:'Assessed sites and school distance screens.',
   paragraphs:['Assessed sites and school distance screens.']},
];
const hits = lib.search(records, 'ROAD DEATHS');
assert.strictEqual(hits.length, 1);
assert.strictEqual(hits[0].record.url, '/a/');
assert.strictEqual(lib.search(records, 'school distance screens')[0].record.url, '/b/');
assert.ok(typeof lib.snippet(hits[0].record, lib.tokenize('road deaths')) === 'string');
assert.ok(lib.snippet(hits[0].record, lib.tokenize('road deaths')).toLowerCase().includes('road deaths'));
console.log('PASS');
""")

    def test_12_ranks_title_hits_above_body_only_hits(self):
        self._node_ok("""
const lib = require(__SEARCH_JS__);
const assert = require('assert');
const records = [
  {url:'/generic/', title:'Generic page | IGB', text:'A passing lead mention.',
   paragraphs:['A passing lead mention.']},
  {url:'/lead/', title:'The Lead Belt | IGB', text:'Assessed contaminated sites.',
   paragraphs:['Assessed contaminated sites.']},
];
const hits = lib.search(records, 'lead');
assert.strictEqual(hits.length, 2);
assert.strictEqual(hits[0].record.url, '/lead/');
console.log('PASS');
""")

    def test_13_query_param_supports_unicode_and_angle_brackets(self):
        self._node_ok("""
const lib = require(__SEARCH_JS__);
const assert = require('assert');
""" + FAKE_DOC_JS + """
(async () => {
const records = [{url:'/bn/', title:'Bangla page | IGB',
  text:'বাংলাদেশ road deaths counting.', paragraphs:['বাংলাদেশ road deaths counting.']}];
// Unicode query parameter
const doc1 = fakeDoc();
lib.init(doc1, {
  fetchImpl: () => Promise.resolve({ ok: true, json: async () => records }),
  location: { search: '?q=' + encodeURIComponent('বাংলা') },
  history: { replaceState() {} },
});
await settle();
assert.strictEqual(doc1.getElementById('q').value, 'বাংলা');
assert.strictEqual(doc1.getElementById('search-results').children.length, 1);
assert.strictEqual(doc1.getElementById('search-results').children[0].children[0].attrs.href, '/bn/');
assert.ok(doc1.getElementById('search-status').textContent.includes('বাংলা'));
// Angle-bracket query is treated as literal text: no crash, no injection, explicit no-results
const doc2 = fakeDoc();
lib.init(doc2, {
  fetchImpl: () => Promise.resolve({ ok: true, json: async () => records }),
  location: { search: '?q=' + encodeURIComponent('<script>alert(1)</script>') },
  history: { replaceState() {} },
});
await settle();
const status = doc2.getElementById('search-status').textContent;
assert.ok(status.includes('<script>alert(1)</script>'), 'query echoed literally');
assert.ok(status.startsWith('No published pages match'));
assert.strictEqual(doc2.getElementById('search-results').children.length, 0);
console.log('PASS');
})().catch(err => { console.error(err); process.exit(1); });
""")

    def test_14_renders_malicious_index_text_as_text_not_html(self):
        self._node_ok("""
const lib = require(__SEARCH_JS__);
const assert = require('assert');
""" + FAKE_DOC_JS + """
const evil = {url:'/x/', title:'<img src=x onerror=alert(1)>Evil title',
  text:'body <script>alert(2)</script> tail',
  paragraphs:['body <script>alert(2)</script> tail']};
const doc = fakeDoc();
const list = doc.getElementById('search-results');
lib.renderResults(doc, list, lib.search([evil], 'body'));
assert.strictEqual(list.children.length, 1);
const tags = walkTags(list);
assert.ok(!tags.includes('script') && !tags.includes('img'),
  'query/index text must never create element nodes');
const text = list.children[0].textContent;
assert.ok(text.includes('<img src=x onerror=alert(1)>Evil title'));
assert.ok(text.includes('<script>alert(2)</script>'));
console.log('PASS');
""")

    def test_15_unavailable_empty_and_prompt_states_are_explicit(self):
        self._node_ok("""
const lib = require(__SEARCH_JS__);
const assert = require('assert');
""" + FAKE_DOC_JS + """
(async () => {
const records = [{url:'/a/', title:'Page | IGB', text:'alpha', paragraphs:['alpha']}];
const settle2 = settle;
// fetch rejects -> unavailable
const docA = fakeDoc();
lib.init(docA, { fetchImpl: () => Promise.reject(new Error('net down')),
  location: { search: '' }, history: { replaceState() {} } });
await settle2();
assert.ok(docA.getElementById('search-status').textContent.toLowerCase().includes('not available'));
assert.strictEqual(docA.getElementById('search-results').children.length, 0);
// fetch resolves empty -> explicit empty state
const docB = fakeDoc();
lib.init(docB, { fetchImpl: () => Promise.resolve({ ok: true, json: async () => [] }),
  location: { search: '' }, history: { replaceState() {} } });
await settle2();
assert.ok(docB.getElementById('search-status').textContent.toLowerCase().includes('empty'));
// index loads, no query -> prompt
const docC = fakeDoc();
lib.init(docC, { fetchImpl: () => Promise.resolve({ ok: true, json: async () => records }),
  location: { search: '' }, history: { replaceState() {} } });
await settle2();
assert.ok(docC.getElementById('search-status').textContent.startsWith('Type a word or phrase'));
console.log('PASS');
})().catch(err => { console.error(err); process.exit(1); });
""")

    def test_16_form_submit_updates_url_and_results(self):
        self._node_ok("""
const lib = require(__SEARCH_JS__);
const assert = require('assert');
""" + FAKE_DOC_JS + """
(async () => {
const records = [{url:'/b/', title:'The Lead Belt | IGB',
  text:'assessed sites', paragraphs:['assessed sites']}];
const doc = fakeDoc();
const pushed = [];
lib.init(doc, { fetchImpl: () => Promise.resolve({ ok: true, json: async () => records }),
  location: { search: '' }, history: { replaceState(n, u, url) { pushed.push(url); } } });
await settle();
const form = doc.getElementById('search-form');
doc.getElementById('q').value = 'lead belt';
form.dispatch('submit', { preventDefault() {} });
assert.ok(pushed[pushed.length - 1].includes('q=lead+belt'), JSON.stringify(pushed));
assert.strictEqual(doc.getElementById('search-results').children.length, 1);
console.log('PASS');
})().catch(err => { console.error(err); process.exit(1); });
""")

    def test_18_source_never_assigns_inner_html(self):
        source = SEARCH_JS.read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", source)
        self.assertIn("textContent", source)


# ---------------------------------------------------------------------------
# Search page template / render
# ---------------------------------------------------------------------------

class SearchPageTests(unittest.TestCase):
    def _renderer(self):
        return _load_module("render_search",
                            ROOT / "docs" / "redesign" / "tools" / "render_search.py")

    def test_17_rendered_search_page_uses_shared_chrome_and_no_pagefind(self):
        renderer = self._renderer()
        html = renderer.render(ROOT)
        for marker in ('class="editorial-header"', "wordmark", "site-menu", "wide-nav",
                       "editorial-footer", 'id="main-content"', 'rel="canonical"',
                       "/assets/css/editorial.css", "/assets/css/editorial-extra.css",
                       "/assets/js/search.js"):
            self.assertIn(marker, html)
        self.assertNotIn("pagefind", html.lower())
        self.assertEqual(html.count("<h1"), 1)
        self.assertIn("<noscript>", html)
        self.assertIn('href="/investigations/"', html)
        self.assertIn('href="/archive/"', html)
        # labelled input, search-type control and 44px target
        self.assertIn('for="q"', html)
        self.assertIn('id="q"', html)
        self.assertIn('type="search"', html)
        self.assertIn('class="search-button"', html)
        self.assertIn("min-height: 44px", html)
        # no-JS form submission browses via GET
        self.assertIn('action="/search/"', html)
        self.assertIn('method="get"', html)
        self.assertNotIn("\r", html)

    def test_19_render_writes_real_search_index_html(self):
        renderer = self._renderer()
        target = renderer.render_search_page(ROOT)
        self.assertEqual(target, ROOT / "search" / "index.html")
        self.assertTrue(target.is_file())
        content = target.read_text(encoding="utf-8")
        self.assertNotIn("pagefind", content.lower())
        self.assertIn("<h1>Search</h1>", content)
        self.assertIn("/assets/js/search.js", content)
        self.assertTrue(content.endswith("\n"))


if __name__ == "__main__":
    unittest.main()
