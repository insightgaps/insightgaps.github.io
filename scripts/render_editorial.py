"""Render evidence-led report JSON as progressive-enhancement static HTML."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "editorial" / "reports"
TEMPLATES = ROOT / "templates" / "editorial"
PUBLIC_ROUTES = {
    "blood-routes": "investigations/blood-routes/index.html",
    "the-impunity-machine": "investigations/the-impunity-machine/index.html",
    "the-lead-belt": "investigations/the-lead-belt/index.html",
    "the-missing-variable": "investigations/the-missing-variable/index.html",
}
REQUIRED_REPORT_KEYS = {
    "slug", "id", "title", "label", "status", "dek", "intro", "image",
    "image_alt", "chapters", "limitations", "methodology", "corrections",
    "resources", "related", "provenance", "editorial_review",
}
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class RenderError(ValueError):
    """A report object is incomplete, unsafe or references a missing asset."""


def _local_path(root: Path, url: str) -> Path:
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not parsed.path.startswith("/") or parsed.path.startswith("//"):
        raise RenderError(f"expected same-origin absolute path, got {url!r}")
    path = (root / parsed.path.lstrip("/")).resolve()
    if root.resolve() not in path.parents and path != root.resolve():
        raise RenderError(f"path escapes site root: {url!r}")
    if not path.is_file() and path.suffix == "":
        index = path / "index.html"
        if index.is_file():
            path = index
    if not path.is_file():
        raise RenderError(f"referenced public file is missing: {url}")
    return path


def _check_reference(root: Path, url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme in ('https', 'http') and parsed.netloc:
        return
    if parsed.scheme or parsed.netloc or not parsed.path.startswith('/') or parsed.path.startswith('//'):
        raise RenderError(f"expected an HTTPS URL or same-origin absolute path, got {url!r}")
    _local_path(root, url)


def validate_report(report: dict, root: Path = ROOT) -> None:
    missing = sorted(REQUIRED_REPORT_KEYS - report.keys())
    if missing:
        raise RenderError(f"{report.get('slug','<unknown>')}: missing fields {missing}")
    slug = report["slug"]
    if not SLUG.fullmatch(slug) or slug not in PUBLIC_ROUTES:
        raise RenderError(f"unsupported report slug: {slug!r}")
    if not isinstance(report["chapters"], list) or len(report["chapters"]) < 3:
        raise RenderError(f"{slug}: expected at least three chapters")
    if report.get("noindex") and slug != "the-missing-variable":
        raise RenderError(f"{slug}: noindex is reserved for the editorial synthesis")
    if report.get("image"):
        _local_path(root, report["image"])
        if not report.get("image_alt"):
            raise RenderError(f"{slug}: cover illustration needs descriptive alt text")
    ids = set()
    for chapter in report["chapters"]:
        for key in ("id", "title", "paragraphs", "sources", "source_note"):
            if not chapter.get(key):
                raise RenderError(f"{slug}: chapter missing {key}")
        if not SLUG.fullmatch(chapter["id"]) or chapter["id"] in ids:
            raise RenderError(f"{slug}: invalid or duplicate chapter id {chapter['id']!r}")
        ids.add(chapter["id"])
        for paragraph in chapter["paragraphs"]:
            if not isinstance(paragraph, str) or not paragraph.strip():
                raise RenderError(f"{slug}/{chapter['id']}: empty narrative paragraph")
        if chapter.get("chart"):
            _local_path(root, chapter["chart"])
            if not chapter.get("chart_alt") or not chapter.get("caption"):
                raise RenderError(f"{slug}/{chapter['id']}: chart needs alt text and caption")
        table = chapter.get("table")
        if table:
            if not table.get("caption") or not table.get("headers") or not table.get("rows"):
                raise RenderError(f"{slug}/{chapter['id']}: incomplete accessible table")
            width = len(table["headers"])
            if any(len(row) != width for row in table["rows"]):
                raise RenderError(f"{slug}/{chapter['id']}: table row width mismatch")
        for source in chapter["sources"]:
            if not source.get("label") or not source.get("url"):
                raise RenderError(f"{slug}/{chapter['id']}: incomplete source reference")
            _check_reference(root, source["url"])
    if report.get("noindex") and not report.get("editorial_review"):
        raise RenderError(f"{slug}: synthesis must surface editorial review state")
    if report.get("noindex"):
        route_path = "/" + PUBLIC_ROUTES[slug].replace("index.html", "")
        meta = '<link rel="canonical" href="https://www.insightgaps.com' + route_path + '">'
        report["_noindex_canonical"] = meta

    for key in ("published", "revised"):
        value = report.get(key, "")
        if value and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise RenderError(f"{slug}: invalid {key} date {value!r}")
    for chapter in report["chapters"]:
        chapter.setdefault("table", None)
        chapter.setdefault("chart", "")
        chapter.setdefault("chart_alt", "")
        chapter.setdefault("caption", "")
        for source in chapter["sources"]:
            _check_reference(root, source["url"])
    for item in report.get("resources", []):
        if item.get("url"):
            _check_reference(root, item["url"])
    for key in ("image",):
        if report.get(key):
            _check_reference(root, report[key])


def make_environment(template_dir: Path = TEMPLATES) -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(("html", "xml")),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env


def render_report(report: dict, root: Path = ROOT, template_dir: Path = TEMPLATES) -> str:
    report.setdefault("noindex", False)
    report.setdefault("image", "")
    report.setdefault("image_alt", "")
    report.setdefault("published", "")
    report.setdefault("revised", "")
    report.setdefault("corrections", [])
    report.setdefault("resources", [])
    report.setdefault("related", [])
    report.setdefault("editorial_review", [])
    report.setdefault("open_questions", [])
    validate_report(report, root)
    route = "/" + PUBLIC_ROUTES[report["slug"]].replace("index.html", "")
    return make_environment(template_dir).get_template("report.html").render(
        report=report,
        canonical_base="https://www.insightgaps.com",
        report_route=route,
        previous_report="/investigations/",
    )


def render_reports(root: Path = ROOT) -> list[Path]:
    outputs = []
    for slug, route in PUBLIC_ROUTES.items():
        data_path = root / "editorial" / "reports" / f"{slug}.json"
        if not data_path.is_file():
            raise RenderError(f"required authoring file missing: {data_path}")
        report = json.loads(data_path.read_text(encoding="utf-8"))
        if report.get("slug") != slug:
            raise RenderError(f"filename/slug mismatch: {data_path}")
        html = render_report(report, root=root)
        target = root / route
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8", newline="\n")
        outputs.append(target)
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        paths = render_reports(args.root.resolve())
    except (OSError, ValueError, KeyError) as exc:
        print(f"render failed: {exc}", file=sys.stderr)
        return 1
    print(f"rendered {len(paths)} reports:")
    for path in paths:
        print(f"  {path.relative_to(args.root.resolve()).as_posix()} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
