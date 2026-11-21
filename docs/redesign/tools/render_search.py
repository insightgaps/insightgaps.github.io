"""Render the static editorial search page from templates/editorial/search.html."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parents[3]
TEMPLATES = ROOT / "templates" / "editorial"
OUTPUT = ROOT / "search" / "index.html"
CANONICAL_BASE = "https://www.insightgaps.com"


class RenderError(ValueError):
    """The search template is missing or failed to render."""


def make_environment(template_dir: Path = TEMPLATES) -> Environment:
    return Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(("html", "xml")),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render(root: Path = ROOT, template_dir: Path = TEMPLATES) -> str:
    template = make_environment(template_dir).get_template("search.html")
    html = template.render(canonical_base=CANONICAL_BASE)
    return html.rstrip("\n") + "\n"


def render_search_page(root: Path = ROOT, template_dir: Path = TEMPLATES,
                       output: Path = OUTPUT) -> Path:
    html = render(root, template_dir)
    target = Path(output) if output else root / "search" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8", newline="\n")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        target = render_search_page(args.root.resolve())
    except (OSError, ValueError) as exc:
        print(f"render failed: {exc}", file=sys.stderr)
        return 1
    print(f"rendered search page: {target.relative_to(args.root.resolve()).as_posix()} "
          f"({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
