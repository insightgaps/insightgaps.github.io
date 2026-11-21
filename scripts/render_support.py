"""Deterministic shared-shell renderer for public editorial/support/legacy routes.

Pipeline
--------
1. `python scripts/render_support.py snapshot` — one-time extraction of the ORIGINAL
   main content of each owned route into editorial/support-source/fragments/ plus a
   manifest.json. The extractor refuses pages that already carry the editorial shell
   (double-wrap guard), so repeated snapshot runs after a render fail loudly instead
   of wrapping shell inside shell.
2. `python scripts/render_support.py` — renders every allowed output from the
   snapshotted fragments through templates/editorial/{header,footer,support}.html.
   Pure function of manifest + fragments: byte-identical across repeated runs.

Owned output set: the 25 editorial/support/trust/legacy routes listed in the parent
task. Primary report pages, the home page, investigation/archive/analysis/search
indexes, and every protected tree are refused with RenderError.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "editorial" / "support-source"
FRAGMENTS_DIR = SOURCE_DIR / "fragments"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"
TEMPLATES = ROOT / "templates" / "editorial"
CANONICAL_BASE = "https://www.insightgaps.com"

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
PROTECTED_PREFIXES = (
    "analysis/", "preservation/", "property-preservation/", "data/", "claims/",
    "methods/", "scratch/", "docs/", "editorial/", "templates/", "scripts/", "tests/",
)

ROUTE_SPEC = {
    "about/index.html": {"kind": "support"},
    "contact/index.html": {"kind": "support", "transforms": ["contact-mailto", "contact-channels"]},
    "evidence/index.html": {"kind": "support"},
    "methodology/index.html": {"kind": "support", "review_note": True},
    "corrections/index.html": {"kind": "support"},
    "trust/ai-use/index.html": {"kind": "support", "transforms": ["ai-use-disclosure"]},
    "trust/corrections/index.html": {"kind": "alias", "canonical_route": "corrections/index.html"},
    "trust/methodology/index.html": {"kind": "alias", "canonical_route": "methodology/index.html"},
    "privacy/index.html": {"kind": "support"},
    "in-progress/index.html": {"kind": "support"},
    "404.html": {"kind": "notfound"},
    "investigations/blood-routes/evidence/index.html": {"kind": "support"},
    "investigations/the-impunity-machine/evidence/index.html": {"kind": "support"},
    "investigations/the-lead-belt/evidence/index.html": {"kind": "support"},
    "investigations/the-impunity-machine/detailed/index.html": {
        "kind": "legacy", "current_report": "/investigations/the-impunity-machine/",
        "legacy_title": "The Impunity Machine"},
    "investigations/the-impunity-machine/methodology/index.html": {"kind": "support"},
    "investigations/the-impunity-machine/tracker/index.html": {
        "kind": "legacy", "current_report": "/investigations/the-impunity-machine/",
        "legacy_title": "The Impunity Machine"},
    "investigations/the-lead-belt/methodology/index.html": {"kind": "support"},
    "investigations/blood-routes-best/index.html": {
        "kind": "legacy", "current_report": "/investigations/blood-routes/",
        "legacy_title": "Blood Routes"},
    "investigations/blood-routes-story/index.html": {
        "kind": "legacy", "current_report": "/investigations/blood-routes/",
        "legacy_title": "Blood Routes"},
    "investigations/blood-routes-v2/index.html": {
        "kind": "legacy", "current_report": "/investigations/blood-routes/",
        "legacy_title": "Blood Routes"},
    "investigations/the-impunity-machine-best/index.html": {
        "kind": "legacy", "current_report": "/investigations/the-impunity-machine/",
        "legacy_title": "The Impunity Machine"},
    "investigations/the-impunity-machine-v2/index.html": {
        "kind": "legacy", "current_report": "/investigations/the-impunity-machine/",
        "legacy_title": "The Impunity Machine"},
    "investigations/the-lead-belt-best/index.html": {
        "kind": "legacy", "current_report": "/investigations/the-lead-belt/",
        "legacy_title": "The Lead Belt"},
    "investigations/the-lead-belt-v2/index.html": {
        "kind": "legacy", "current_report": "/investigations/the-lead-belt/",
        "legacy_title": "The Lead Belt"},
}
assert set(ROUTE_SPEC) == ALLOWED_OUTPUTS, "route spec and allowed outputs diverged"

ALIAS_ROBOTS = "noindex, follow"
LEGACY_ROBOTS = "noindex, follow"
NOTFOUND_ROBOTS = "noindex, follow"

REVIEW_NOTE = (
    '<div class="review-note" role="note">'
    '<p><strong>Local preview review note &#8212; 18 November 2026.</strong> '
    'The generated layout, narrative and illustrations in this local redesign preview '
    'are drafts requiring human editorial review before publication, and AI-generated '
    'images are labelled as such. This note records a local-preview state and does not '
    'amend the methodology or its AI rules stated above.</p>'
    '</div>\n'
)

CONTACT_MAILTO_LINK = '<a href="mailto:insightgaps@gmail.com">insightgaps@gmail.com</a>'
CONTACT_DRAFT_INSTRUCTIONS = (
    '<p>Domain address, owner decision: no domain email address is published in this '
    'draft. If the owner approves one, it will replace the address above; no domain '
    'address is invented here.</p>'
)
CONTACT_CHANNEL_REPLACEMENT = (
    '<p>This site offers exactly one contact channel: the email address above. There is '
    'no contact form, no telephone line, and no messaging account published on this '
    'site. No secure dropbox is offered on this site. Do not send sensitive identifying '
    'information through ordinary email.</p>'
)

AIUSE_DISCLOSURE = (
    '<div class="review-note" role="note">'
    '<p><strong>Local preview disclosure &#8212; 18 November 2026.</strong> '
    'This page currently describes a local redesign preview, not a published site. '
    'In this preview, AI tools have assisted with layout, drafting and cover-art '
    'generation. Generated layout and narrative are drafts requiring human editorial '
    'review before publication, and AI-generated images are labelled as illustrations. '
    'The policy below is preserved unchanged as the historical statement published '
    'before this rebuild began, so this page does not claim the preview already '
    'complies with it.</p>'
    '</div>\n'
    '<h2 id="historical-policy">Historical policy statement &#8212; preserved '
    'unchanged</h2>'
)


class RenderError(ValueError):
    """A support route is not allowed, incomplete or unsafe."""


class DoubleWrapError(RenderError):
    """The source page already carries the editorial shell; extraction refused."""


class _MainLocator(HTMLParser):
    """Find the byte range of the inner content of <main id="main-content">."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.start_pos = None

    def handle_starttag(self, tag, attrs):
        if self.start_pos is None and tag == "main" and dict(attrs).get("id") == "main-content":
            self.start_pos = self.getpos()


def _offset_of(text: str, line: int, col: int) -> int:
    lines = text.split("\n")
    return sum(len(part) + 1 for part in lines[: line - 1]) + (col - 1)


def extract_main(source_text: str) -> str:
    """Extract the exact original inner HTML of <main id="main-content">."""
    if "editorial-header" in source_text:
        raise DoubleWrapError(
            "source page already carries the editorial shell; refusing to re-extract "
            "(double-wrap guard)")
    parser = _MainLocator()
    parser.feed(source_text)
    parser.close()
    if parser.start_pos is None:
        raise RenderError("no <main id=\"main-content\"> found in source page")
    tag_start = _offset_of(source_text, *parser.start_pos)
    content_start = source_text.index(">", tag_start) + 1
    main_end = source_text.index("</main>", content_start)
    if source_text.count("</main>") != 1:
        raise RenderError("expected exactly one </main> in source page")
    return source_text[content_start:main_end]


def _head_meta(source_text: str, pattern: str, label: str) -> str | None:
    head = source_text[: source_text.index("</head>")]
    match = re.search(pattern, head, re.S)
    if match is None:
        return None
    return unescape(match.group(1)).strip() or None


def _extract_style_blocks(source_text: str) -> str:
    """Preserve page-specific <style> blocks (they may sit in body before main)
    so the migrated body keeps its original presentation. Parent may scope them later."""
    blocks = re.findall(r"<style>.*?</style>", source_text, re.S)
    return "\n".join(blocks)


def _legacy_notice_html(spec: dict, *, add_heading: bool = False) -> str:
    title = spec["legacy_title"]
    current = spec["current_report"]
    heading = (
        f'<h1 class="legacy-page-title">{title} &#8212; historical version</h1>\n'
        if add_heading else ""
    )
    return (
        '<div class="legacy-notice" role="note">'
        f'<p><strong>Legacy version &#8212; preserved for the record.</strong> '
        f'This is a historical alternate presentation of {title}. It stays at its '
        'original address with its original body, status and corrections intact. '
        'This page is not indexed.</p>'
        f'<p>Read the current report: <a href="{current}">{title} &#8212; current '
        'version</a>.</p>'
        '</div>\n'
        + heading
    )


def _transform_fragment(route: str, fragment: str) -> tuple[str, list[str]]:
    """One-time, deterministic authorized edits applied during snapshot."""
    edits: list[str] = []
    spec = ROUTE_SPEC[route]
    if "contact-channels" in spec.get("transforms", []):
        if CONTACT_DRAFT_INSTRUCTIONS not in fragment:
            raise RenderError(f"{route}: expected internal draft-instruction paragraph, "
                              "not found (content may have drifted)")
        fragment = fragment.replace(CONTACT_DRAFT_INSTRUCTIONS, CONTACT_CHANNEL_REPLACEMENT, 1)
        edits.append("internal-draft-instructions-replaced-with-honest-channel-limitation")
    if "contact-mailto" in spec.get("transforms", []):
        if "insightgaps@gmail.com" not in fragment:
            raise RenderError(f"{route}: expected bureau address, not found")
        fragment = fragment.replace("insightgaps@gmail.com", CONTACT_MAILTO_LINK, 1)
        edits.append("bureau-address-is-now-a-real-mailto-link")
    if "ai-use-disclosure" in spec.get("transforms", []):
        if "</h1>" not in fragment:
            raise RenderError(f"{route}: expected h1, not found")
        fragment = fragment.replace("</h1>", "</h1>" + AIUSE_DISCLOSURE, 1)
        edits.append("local-preview-disclosure-added")
        edits.append("original-policy-preserved-and-labelled-historical")
    return fragment, edits


def snapshot(root: Path = ROOT) -> dict:
    """Extract fragments and write the manifest once. Refuses wrapped pages."""
    manifest = {
        "generator": "scripts/render_support.py snapshot",
        "extraction": {
            "method": "stdlib HTMLParser locates <main id=\"main-content\">; str.find "
                      "captures everything up to the single </main> terminator",
            "guard": "refuses pages that already contain editorial-header "
                     "(double-wrap guard)",
            "note": "fragments are the one-time snapshot of the ORIGINAL main content; "
                    "the renderer never re-extracts from rendered pages",
        },
        "allowed_outputs": sorted(ALLOWED_OUTPUTS),
        "routes": {},
    }
    FRAGMENTS_DIR.mkdir(parents=True, exist_ok=True)
    for route in sorted(ALLOWED_OUTPUTS):
        source = root / route
        if not source.is_file():
            raise RenderError(f"source page missing: {source}")
        text = source.read_text(encoding="utf-8")
        fragment = extract_main(text)
        spec = ROUTE_SPEC[route]
        fragment, edits = _transform_fragment(route, fragment)
        title = _head_meta(text, r"<title>(.*?)</title>", "title")
        if not title:
            raise RenderError(f"{route}: no <title> found")
        entry = {
            "fragment": f"fragments/{route.replace('/', '__')}",
            "title": title,
            "description": _head_meta(
                text, r'<meta\s+name="description"\s+content="(.*?)"\s*/?>', "description")
            or "",
            "canonical": _head_meta(
                text, r'<link\s+rel="canonical"\s+href="(.*?)"\s*/?>', "canonical") or "",
            "robots": _head_meta(
                text, r'<meta\s+name="robots"\s+content="(.*?)"\s*/?>', "robots") or "",
            "h1_count": fragment.count("<h1"),
            "head_extra": _extract_style_blocks(text),
            "kind": spec["kind"],
        }
        if spec.get("current_report"):
            entry["current_report"] = spec["current_report"]
            entry["legacy_title"] = spec["legacy_title"]
        if spec.get("review_note"):
            entry["review_note"] = True
        if edits:
            entry["edits"] = edits
        (FRAGMENTS_DIR / entry["fragment"].rsplit("/", 1)[1]).write_text(
            fragment, encoding="utf-8", newline="\n")
        manifest["routes"][route] = entry
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def load_manifest() -> dict:
    if not MANIFEST_PATH.is_file():
        raise RenderError(
            "editorial/support-source/manifest.json missing; run "
            "`python scripts/render_support.py snapshot` once against the original pages")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    extra = set(manifest.get("routes", {})) - ALLOWED_OUTPUTS
    if extra:
        raise RenderError(f"manifest contains routes outside the allowed set: {sorted(extra)}")
    missing = ALLOWED_OUTPUTS - set(manifest.get("routes", {}))
    if missing:
        raise RenderError(f"manifest missing routes: {sorted(missing)}")
    return manifest


def load_fragment(rel_path: str, root: Path = ROOT) -> str:
    path = root / "editorial" / "support-source" / rel_path
    if not path.is_file():
        raise RenderError(f"fragment missing: {path}")
    return path.read_text(encoding="utf-8")


def _resolve_meta(manifest: dict, route: str) -> dict:
    entry = manifest["routes"][route]
    spec = ROUTE_SPEC[route]
    robots = entry["robots"]
    if spec["kind"] == "alias":
        robots = ALIAS_ROBOTS
        canonical = manifest["routes"][spec["canonical_route"]]["canonical"]
    elif spec["kind"] == "legacy":
        robots = LEGACY_ROBOTS
        canonical = entry["canonical"]
    elif spec["kind"] == "notfound":
        robots = NOTFOUND_ROBOTS
        canonical = CANONICAL_BASE + "/404.html"
    else:
        canonical = entry["canonical"]
    if not canonical.startswith("https://"):
        raise RenderError(f"{route}: canonical is not HTTPS: {canonical!r}")
    return {
        "title": entry["title"],
        "description": entry["description"],
        "canonical": canonical,
        "robots": robots or "",
        "head_extra": entry["head_extra"],
    }


def make_environment(template_dir: Path = TEMPLATES) -> Environment:
    return Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(("html", "xml")),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_route(route: str, root: Path = ROOT, template_dir: Path = TEMPLATES,
                 manifest: dict | None = None) -> str:
    if route not in ALLOWED_OUTPUTS:
        raise RenderError(f"route not in the owned allowed set: {route!r}")
    if route.startswith(PROTECTED_PREFIXES):
        raise RenderError(f"route touches a protected tree: {route!r}")
    if manifest is None:
        manifest = load_manifest()
    entry = manifest["routes"][route]
    spec = ROUTE_SPEC[route]
    meta = _resolve_meta(manifest, route)
    body = load_fragment(entry["fragment"], root=root)
    legacy_notice = _legacy_notice_html(
        spec,
        add_heading=(spec["kind"] == "legacy" and entry["h1_count"] == 0),
    ) if spec["kind"] == "legacy" else ""
    review_note = REVIEW_NOTE if entry.get("review_note") else ""
    template = make_environment(template_dir).get_template("support.html")
    return template.render(
        title=meta["title"],
        description=meta["description"],
        canonical=meta["canonical"],
        robots=meta["robots"],
        head_extra=meta["head_extra"],
        legacy_notice=legacy_notice,
        body=body,
        show_review_note=bool(review_note),
        review_note=review_note,
    )


def render_all(out_dir: Path = ROOT, root: Path = ROOT) -> list[Path]:
    manifest = load_manifest()
    written: list[Path] = []
    for route in sorted(ALLOWED_OUTPUTS):
        html = render_route(route, root=root, manifest=manifest)
        target = out_dir / route
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def verify_on_disk(out_dir: Path = ROOT, root: Path = ROOT) -> list[str]:
    manifest = load_manifest()
    mismatches: list[str] = []
    for route in sorted(ALLOWED_OUTPUTS):
        target = out_dir / route
        if not target.is_file():
            mismatches.append(f"missing on disk: {route}")
            continue
        expected = render_route(route, root=root, manifest=manifest)
        on_disk = target.read_text(encoding="utf-8")
        if on_disk != expected:
            mismatches.append(f"differs from renderer: {route}")
    return mismatches


def write_receipt(receipt_path: Path, out_dir: Path = ROOT, root: Path = ROOT) -> dict:
    manifest = load_manifest()
    outputs = []
    for route in sorted(ALLOWED_OUTPUTS):
        target = out_dir / route
        data = target.read_bytes()
        outputs.append({
            "path": route,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "kind": manifest["routes"][route]["kind"],
        })
    mismatches = verify_on_disk(root=root)
    receipt = {
        "generated_utc": None,  # filled below
        "generator": "scripts/render_support.py --receipt",
        "output_route_count": len(outputs),
        "verify_on_disk": "ok" if not mismatches else mismatches,
        "outputs": outputs,
    }
    receipt["generated_utc"] = _utc_now()
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def _utc_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="repo root for sources/fragments (default: script location)")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="render outputs here instead of the repo root")
    parser.add_argument("--route", default=None, help="render a single allowed route")
    parser.add_argument("--snapshot", action="store_true",
                        help="one-time fragment+manifest extraction from original pages")
    parser.add_argument("--verify", action="store_true",
                        help="compare on-disk outputs with a fresh render; exit 1 on drift")
    parser.add_argument("--receipt", type=Path, default=None,
                        help="write a verification receipt JSON here")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.snapshot:
            manifest = snapshot(root)
            print(f"snapshotted {len(manifest['routes'])} routes into editorial/support-source/")
            return 0
        out_dir = (args.out_dir or root).resolve()
        if args.route:
            html = render_route(args.route, root=root)
            target = out_dir / args.route
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(html, encoding="utf-8", newline="\n")
            print(f"rendered {args.route} ({len(html.encode('utf-8'))} bytes)")
            return 0
        written = render_all(out_dir, root=root)
        print(f"rendered {len(written)} support routes into {out_dir}")
        if args.verify:
            mismatches = verify_on_disk(out_dir=out_dir, root=root)
            if mismatches:
                print("verify FAILED:")
                for item in mismatches:
                    print(f"  {item}")
                return 1
            print("verify ok: every on-disk output matches a fresh render")
        if args.receipt:
            write_receipt(args.receipt, out_dir=out_dir, root=root)
            print(f"receipt written to {args.receipt}")
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"render_support failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
