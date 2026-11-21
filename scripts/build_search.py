"""Generate a compact local search index from an explicit public route allowlist.

Scope guardrails
- Only the approved public ROUTES are ever read; nothing under analysis/,
  data/, or any private/draft location is touched.
- Pages carrying a ``noindex`` robots meta are skipped defensively.
- Site chrome (nav, footer, summary, menus) and internal reconciliation
  notes (.review-issues, .source-note) are excluded from indexed text.
- Whole-page semantic text is indexed without a silent size cap, and
  paragraphs are kept separately for snippet display.

Output: one JSON array of {"url", "title", "text", "paragraphs"} records,
terminated with a real newline.
"""
from __future__ import annotations

import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
ROUTES = [
    ("/", "index.html"), ("/investigations/", "investigations/index.html"),
    ("/investigations/blood-routes/", "investigations/blood-routes/index.html"),
    ("/investigations/blood-routes/evidence/", "investigations/blood-routes/evidence/index.html"),
    ("/investigations/the-impunity-machine/", "investigations/the-impunity-machine/index.html"),
    ("/investigations/the-impunity-machine/evidence/", "investigations/the-impunity-machine/evidence/index.html"),
    ("/investigations/the-impunity-machine/methodology/", "investigations/the-impunity-machine/methodology/index.html"),
    ("/investigations/the-impunity-machine/detailed/", "investigations/the-impunity-machine/detailed/index.html"),
    ("/investigations/the-impunity-machine/tracker/", "investigations/the-impunity-machine/tracker/index.html"),
    ("/investigations/the-lead-belt/", "investigations/the-lead-belt/index.html"),
    ("/investigations/the-lead-belt/evidence/", "investigations/the-lead-belt/evidence/index.html"),
    ("/investigations/the-lead-belt/methodology/", "investigations/the-lead-belt/methodology/index.html"),
    ("/about/", "about/index.html"), ("/methodology/", "methodology/index.html"),
    ("/corrections/", "corrections/index.html"), ("/trust/ai-use/", "trust/ai-use/index.html"),
    ("/evidence/", "evidence/index.html"), ("/contact/", "contact/index.html"),
    ("/analysis/", "analysis/index.html"), ("/archive/", "archive/index.html"),
    ("/learn/", "learn/index.html"),
]

# Exact unavailable master-workbook names are public disclosures in source
# prose, but are not useful search terms and must not be indexed.
_SEARCH_REDACTIONS = (
    "BD-INV-002_Master_Evidence_File.xlsx",
    "BD-INV-003_LeadBelt_MasterDataset_v5.csv",
    "BD-INV-003_LeadBelt_MasterDataset_v5.xlsx",
    "PP-ANA-001_PropertyPreservation_MasterDataset.xlsx",
)


def _search_safe_text(text: str) -> str:
    for filename in _SEARCH_REDACTIONS:
        text = text.replace(filename, "[unavailable master dataset]")
    return text


# Elements whose text never belongs in the index.
_DROP_TAGS = {"script", "style", "noscript", "template", "head", "nav", "footer", "summary"}
# Classes holding internal reconciliation docs or menu/reader controls.
_DROP_CLASSES = {"review-issues", "source-note", "site-menu", "reader-controls", "skip-link"}
# Site chrome headers (kept out even in the no-<main> fallback path); content
# headers such as .report-intro and .index-intro remain indexed.
_CHROME_HEADER_CLASSES = {"site-header", "editorial-header"}
# Block boundaries that end the current paragraph.
_BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd", "td",
               "th", "figcaption", "blockquote", "pre", "caption", "br"}
# End tags after which trailing text is flushed.
_FLUSH_ENDS = _BLOCK_TAGS | {"div", "section", "article", "header", "main",
                             "tr", "details", "ul", "ol", "dl", "table",
                             "form", "body"}


class PageText(HTMLParser):
    """Extract title, whole-page semantic text and paragraphs from one page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts = []
        self.in_title = False
        self.noindex = False
        self.drop = 0
        self.class_drop = 0
        self.class_stack = []
        self.in_head = False
        self.main_seen = False
        self.main_depth = 0
        self.para = []
        self.paragraphs = []

    def _active(self) -> bool:
        if self.drop or self.class_drop or self.in_head:
            return False
        if self.main_seen:
            return self.main_depth > 0
        return True

    def _flush(self):
        text = " ".join(self.para).strip()
        if text:
            self.paragraphs.append(text)
        self.para = []

    def handle_starttag(self, tag, attrs):
        attr = {k.lower(): v for k, v in attrs}
        classes = set((attr.get("class") or "").split())
        if tag in _DROP_TAGS:
            self.drop += 1
        if classes & _DROP_CLASSES or (tag == "header" and classes & _CHROME_HEADER_CLASSES):
            self.class_drop += 1
            self.class_stack.append(tag)
        if tag == "head":
            self.in_head = True
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.main_seen = True
            self.main_depth += 1
        if tag == "meta" and attr.get("name") == "robots":
            if "noindex" in (attr.get("content") or "").lower():
                self.noindex = True
        if tag in _BLOCK_TAGS:
            self._flush()

    def handle_endtag(self, tag):
        if tag in _DROP_TAGS and self.drop:
            self.drop -= 1
        if self.class_stack and tag == self.class_stack[-1]:
            self.class_stack.pop()
            if self.class_drop:
                self.class_drop -= 1
        if tag == "head":
            self.in_head = False
        if tag == "title":
            self.in_title = False
        if tag == "main" and self.main_depth:
            self.main_depth -= 1
        if tag in _FLUSH_ENDS:
            self._flush()

    def handle_data(self, data):
        text = " ".join(data.split())
        if not text:
            return
        if self.in_title:
            self.title_parts.append(text)
        if not self._active():
            return
        self.para.append(text)

    def result(self):
        self._flush()
        title = " ".join(self.title_parts).strip()
        paragraphs = self.paragraphs
        return {"title": title, "text": " ".join(paragraphs), "paragraphs": paragraphs}


def parse_page(path: Path) -> dict | None:
    """Parse one HTML page; returns None when the page must not be indexed."""
    parser = PageText()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    parser.close()
    if parser.noindex:
        return None
    return parser.result()


def build(root=ROOT, output=None, routes=None):
    records = []
    for url, rel in (routes if routes is not None else ROUTES):
        path = root / rel
        if not path.is_file():
            raise FileNotFoundError(f"approved search route missing: {rel}")
        parsed = parse_page(path)
        if parsed is None:
            continue
        parsed["text"] = _search_safe_text(parsed["text"])
        parsed["paragraphs"] = [_search_safe_text(p) for p in parsed["paragraphs"]]
        records.append({
            "url": url,
            "title": parsed["title"] or url,
            "text": parsed["text"],
            "paragraphs": parsed["paragraphs"],
        })
    target = Path(output) if output else root / "search-index.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(records, ensure_ascii=False, separators=(",", ":")) + "\n"
    target.write_text(payload, encoding="utf-8", newline="\n")
    return target, records


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--output", type=Path)
    a = ap.parse_args(argv)
    target, rows = build(a.root.resolve(), a.output)
    print(f"index: {len(rows)} approved public pages -> {target} "
          f"({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())