"""Insight Gaps — scoped build validation gate (fail-closed).

Validates packaged build output (public/) against the managed editorial
surface: metadata (title/canonical/description/og:image, main landmark and
h1), internal href/src references, CSS url() references, fragments (against
actual target IDs), the approved public evidence datasets, the generated
search index and the sitemap. The protected analysis/property-preservation
and preservation trees are preserved verbatim and excluded from content
validation.

Broken internal references (including /_pagefind/ and /data/ links) are
ERRORS — there are no blanket link baselines. Legacy fragment issues may be
tolerated ONLY as precise, named FRAGMENT_BASELINES entries (exact route +
exact href, documented reason); anything unlisted and broken is an error.

Trust alias routes (/trust/corrections/, /trust/methodology/) are validated
as explicit aliases: the page must be noindex, its canonical must point
EXACTLY at /corrections/ or /methodology/ respectively, and the target route
must exist in the output. A valid alias produces no warning.

The corrections page is plain HTML source (no corrections.log.jsonl exists);
it is validated like any other managed page.

Run: python scripts/validate.py [--public PATH] [--base URL]
Exit 0 = deployable; 1 = any error. Warnings do not block.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from build import (ALLOWLIST_ROUTES, CONDITIONAL_ROUTES, PUBLIC_DATA_FILES,
                   PROTECTED_VERBATIM)

ROOT = Path(__file__).resolve().parent.parent

LEAK_PATTERNS = [
    re.compile(r"Anik_OS", re.I),
    re.compile(r"insightgaps-os", re.I),
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"api[_-]?key\s*[=:]\s*['\"][A-Za-z0-9]{16,}", re.I),
    re.compile(r"GEMINI_API_KEY|VITE_GEMINI"),
]

# Protected trees are invisible to content validation (verbatim copies).
PROTECTED_PREFIXES = tuple("/" + d + "/" for d in PROTECTED_VERBATIM)

# Explicit trust alias routes: route -> canonical target. Valid ONLY when
# the page is noindex AND its canonical points exactly at the target AND
# the target route exists in the output. Valid aliases produce no warning.
ALIAS_ROUTES = {
    "/trust/corrections/": "/corrections/",
    "/trust/methodology/": "/methodology/",
}

# Precise legacy fragment exemptions. Each entry names an exact route and an
# exact href (with fragment); nothing else is ever skipped. Example entry:
#   {"name": "legacy-scene-anchor",
#    "route": "/investigations/blood-routes/",
#    "href": "/investigations/blood-routes/#scenes",
#    "reason": "<documented issue + fix owner>"}
FRAGMENT_BASELINES: list[dict] = []


def _route(rel: str) -> str:
    """'about/index.html' -> '/about/', 'index.html' -> '/', '404.html' -> '/404.html'"""
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


MANAGED_ROUTES = frozenset(_route(r) for r in ALLOWLIST_ROUTES + CONDITIONAL_ROUTES)
MANAGED_KEYS = frozenset("/" + r for r in ALLOWLIST_ROUTES + CONDITIONAL_ROUTES)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_public(public: Path) -> dict[str, Path]:
    files: dict[str, Path] = {}
    for p in public.rglob("*"):
        if p.is_file():
            files.setdefault("/" + p.relative_to(public).as_posix(), p)
    return files


def resolve_file(files: dict[str, Path], href: str) -> str | None:
    """Map a same-origin URL/path to an output file rel key (or None)."""
    path = urlparse(href).path
    if path in files:
        return path
    if not path.endswith("/") and path + "/index.html" in files:
        return path + "/index.html"
    if path.endswith("/") and path + "index.html" in files:
        return path + "index.html"
    return None


def resolve_route(files: dict[str, Path], href: str) -> bool:
    return resolve_file(files, href) is not None


def strip_noise(text: str) -> tuple[str, str]:
    """Return (text without HTML comments, text without script blocks)."""
    no_comments = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    no_scripts = re.sub(r"<script\b.*?</script>", "", text, flags=re.S | re.I)
    return no_comments, no_scripts


def self_route(rel: str) -> str:
    """Output rel path ('/about/index.html') -> route ('/about/')."""
    if rel == "/index.html":
        return "/"
    if rel.endswith("/index.html"):
        return rel[: -len("index.html")]
    return rel


def is_protected(rel: str) -> bool:
    return any(rel.startswith(p) or rel.rstrip("/") == p.rstrip("/")
               for p in PROTECTED_PREFIXES)


def has_noindex(text: str) -> bool:
    """True when the page carries a robots meta containing 'noindex'."""
    for m in re.finditer(
            r'<meta\s+name=["\']robots["\'][^>]*content=["\']([^"\']*)["\'][^>]*>',
            text, re.I):
        if "noindex" in m.group(1).lower():
            return True
    for m in re.finditer(
            r'<meta\s+content=["\']([^"\']*)["\'][^>]*name=["\']robots["\'][^>]*>',
            text, re.I):
        if "noindex" in m.group(1).lower():
            return True
    return False


def fragment_baseline(route: str, href: str) -> dict | None:
    for rule in FRAGMENT_BASELINES:
        if rule.get("route") == route and rule.get("href") == href:
            return rule
    return None


def check_metadata(files: dict[str, Path], rep: Report, base: str) -> None:
    for rel, path in files.items():
        if rel not in MANAGED_KEYS or not rel.endswith(".html"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        _, no_scripts = strip_noise(text)
        route = self_route(rel)
        titles = re.findall(r"<title[^>]*>", no_scripts)
        if len(titles) != 1:
            rep.error(f"{rel}: expected exactly 1 <title>, found {len(titles)}")
        canons = re.findall(r'<link rel="canonical" href="([^"]*)"', text)
        if route in ALIAS_ROUTES:
            target = ALIAS_ROUTES[route]
            if len(canons) != 1:
                rep.error(f"{rel}: alias page: expected exactly 1 canonical "
                          f"pointing at {base}{target}, found {len(canons)}")
            elif canons[0] != base + target:
                rep.error(f"{rel}: alias canonical {canons[0]} != "
                          f"{base}{target} (explicit alias target)")
            if not has_noindex(text):
                rep.error(f"{rel}: alias page must be noindex (it duplicates "
                          f"{target})")
            if resolve_file(files, target) is None:
                rep.error(f"{rel}: alias target route missing from output: "
                          f"{target}")
        else:
            if len(canons) != 1:
                rep.error(f"{rel}: expected exactly 1 canonical, found "
                          f"{len(canons)}")
            elif canons[0] != base + route:
                rep.error(f"{rel}: canonical {canons[0]} != self "
                          f"({base}{route})")
        if not re.search(r'<meta name="description" content="[^"]+"', text):
            rep.error(f"{rel}: missing meta description")
        og = re.search(r'property="og:image"\s+content="([^"]*)"', text)
        if not og:
            rep.warn(f"{rel}: no og:image")
        elif not og.group(1).startswith("http"):
            rep.error(f"{rel}: og:image not absolute: {og.group(1)}")
        mains = re.findall(r"<main\b", no_scripts)
        if len(mains) != 1:
            rep.error(f"{rel}: expected exactly 1 <main> landmark, found "
                      f"{len(mains)}")
        h1s = re.findall(r"<h1[\s>]", no_scripts)
        if len(h1s) != 1:
            rep.error(f"{rel}: expected exactly 1 <h1>, found {len(h1s)}")


def check_links(files: dict[str, Path], rep: Report) -> None:
    href_re = re.compile(r'(?:href|src)="([^"]+)"')
    id_re = re.compile(r'\bid=["\']([^"\']+)["\']')
    name_re = re.compile(r'\bname=["\']([^"\']+)["\']')
    for rel, path in files.items():
        if rel not in MANAGED_KEYS or not rel.endswith(".html"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        text, _ = strip_noise(text)
        for href in href_re.findall(text):
            if href.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
                continue
            if href == "" or href.startswith("${") or "{{" in href:
                continue
            if not href.startswith(("/", "#")):
                rep.warn(f"{rel}: relative link {href!r}")
                continue
            parsed = urlparse(href)
            path_part = parsed.path
            frag = unquote(parsed.fragment)
            if path_part:
                target = resolve_file(files, path_part)
                if target is None:
                    rep.error(f"{rel}: broken internal reference {href}")
                    continue
            else:
                target = rel
            if frag and target.endswith(".html"):
                ttext, _ = strip_noise(
                    files[target].read_text(encoding="utf-8", errors="replace"))
                ids = set(id_re.findall(ttext)) | set(name_re.findall(ttext))
                if frag not in ids:
                    rule = fragment_baseline(self_route(rel), href)
                    if rule:
                        rep.warn(f"baseline:{rule['name']}: {rel} -> {href} — "
                                 f"{rule['reason']}")
                    else:
                        rep.error(f"{rel}: fragment target missing: {href} "
                                  f"(no id/name {frag!r} on {target})")


def check_css_refs(files: dict[str, Path], rep: Report) -> None:
    """Validate url() references in packaged CSS and inline <style> blocks."""
    url_re = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.S)
    for rel, path in files.items():
        base_dir = posixpath.dirname(rel)
        if rel.endswith(".css"):
            text = path.read_text(encoding="utf-8", errors="replace")
        elif rel in MANAGED_KEYS and rel.endswith(".html"):
            html, _ = strip_noise(
                path.read_text(encoding="utf-8", errors="replace"))
            text = " ".join(re.findall(
                r"<style\b[^>]*>(.*?)</style>", html, flags=re.S | re.I))
            if not text.strip():
                continue
        else:
            continue
        for _, u in url_re.findall(text):
            u = u.strip()
            if not u or u.startswith(("http://", "https://", "data:", "#")):
                continue
            if u.startswith("/"):
                if resolve_file(files, u) is None:
                    rep.error(f"{rel}: CSS url() reference missing from "
                              f"output: {u}")
            else:
                target = posixpath.normpath(posixpath.join(base_dir, u))
                if target not in files:
                    rep.error(f"{rel}: CSS url() reference missing from "
                              f"output: {u} (resolved to {target})")


def check_leaks(files: dict[str, Path], rep: Report) -> None:
    for rel, path in files.items():
        if rel not in MANAGED_KEYS or is_protected(rel):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for pat in LEAK_PATTERNS:
            m = pat.search(text)
            if m:
                rep.error(f"{rel}: leak pattern matched ({m.group(0)[:24]}...)")
                break


def check_public_data(files: dict[str, Path], rep: Report) -> None:
    """Re-verify the approved public evidence datasets in the output:
    coordinates/counts sane, bus names/operators null, CSVs well-formed."""
    j = files.get("/data/blood_routes_accidents.json")
    if j:
        try:
            records = json.loads(j.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            rep.error(f"data/blood_routes_accidents.json unreadable: {exc}")
            records = None
        if isinstance(records, list):
            for i, r in enumerate(records):
                tag = f"data/blood_routes_accidents.json[{i}]"
                if not isinstance(r, dict):
                    rep.error(f"{tag}: record must be an object")
                    continue
                lat, lon = r.get("lat"), r.get("lon")
                if (not isinstance(lat, (int, float)) or isinstance(lat, bool)
                        or not (-90 <= lat <= 90)):
                    rep.error(f"{tag}: invalid latitude {lat!r}")
                if (not isinstance(lon, (int, float)) or isinstance(lon, bool)
                        or not (-180 <= lon <= 180)):
                    rep.error(f"{tag}: invalid longitude {lon!r}")
                for f in ("deaths", "injuries"):
                    v = r.get(f)
                    if v is not None and (not isinstance(v, int)
                                          or isinstance(v, bool) or v < 0):
                        rep.error(f"{tag}: invalid {f} count {v!r}")
                for f in ("bus_name", "bus_operator"):
                    if r.get(f) not in (None, ""):
                        rep.error(f"{tag}: {f} must be null (client-data "
                                  f"leak gate): {r[f]!r}")
        elif records is not None:
            rep.error("data/blood_routes_accidents.json: expected a list of "
                      "records")
    for name in PUBLIC_DATA_FILES:
        if not name.endswith(".csv"):
            continue
        p = files.get(f"/data/{name}")
        if not p:
            continue
        try:
            rows = list(csv.reader(
                p.read_text(encoding="utf-8-sig", errors="replace").splitlines()))
        except (OSError, csv.Error) as exc:
            rep.error(f"data/{name} unreadable: {exc}")
            continue
        if not rows or not any(rows[0]):
            rep.error(f"data/{name}: missing header row")
            continue
        header = rows[0]
        ncol = len(header)
        if ncol < 3:
            rep.error(f"data/{name}: header has fewer than 3 columns")
        lower = [c.strip().lower() for c in header]
        leak_cols = [c for c in ("bus_name", "bus_operator", "operator")
                     if c in lower]
        if leak_cols:
            rep.error(f"data/{name}: header carries client-data columns: "
                      f"{', '.join(leak_cols)}")
        for i, row in enumerate(rows[1:], start=2):
            if not any(row):
                continue
            if len(row) < ncol:
                rep.error(f"data/{name}: row {i} has {len(row)} fields, "
                          f"expected {ncol}")
            elif len(row) > ncol:
                rep.warn(f"data/{name}: row {i} has {len(row)} fields, "
                         f"expected {ncol} (likely unquoted commas in the "
                         f"notes column)")


def check_search_index(files: dict[str, Path], rep: Report) -> None:
    idx = files.get("/search-index.json")
    if not idx:
        return
    try:
        records = json.loads(idx.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        rep.error(f"search-index.json unreadable: {exc}")
        return
    if not isinstance(records, list) or not records:
        rep.error("search-index.json must be a non-empty list of records")
        return
    seen: set[str] = set()
    for i, r in enumerate(records):
        tag = f"search-index.json[{i}]"
        if not isinstance(r, dict):
            rep.error(f"{tag}: record must be an object")
            continue
        url = r.get("url")
        if not isinstance(url, str) or not url.startswith("/"):
            rep.error(f"{tag}: missing or invalid url {url!r}")
            continue
        if url in seen:
            rep.error(f"{tag}: duplicate url {url}")
        seen.add(url)
        target = resolve_file(files, url)
        if target is None:
            rep.error(f"{tag}: url missing from output: {url}")
            continue
        if target.endswith(".html"):
            page_text = files[target].read_text(encoding="utf-8",
                                                errors="replace")
            if has_noindex(page_text):
                rep.error(f"{tag}: url points at a noindex page (drafts must "
                          f"not be searchable): {url}")
        if not isinstance(r.get("title"), str) or not r["title"]:
            rep.error(f"{tag}: missing title")
        if not isinstance(r.get("text"), str):
            rep.error(f"{tag}: missing text")


def check_sitemap(files: dict[str, Path], rep: Report, base: str) -> None:
    sm = files.get("/sitemap.xml")
    if not sm:
        return  # optional (fixtures); the build always ships it
    text = sm.read_text(encoding="utf-8", errors="replace")
    locs = re.findall(r"<loc>([^<]+)</loc>", text)
    if len(locs) != len(set(locs)):
        rep.error("sitemap contains duplicate URLs")
    sitemap_paths: set[str] = set()
    for loc in locs:
        if not loc.startswith(base):
            rep.error(f"sitemap contains non-canonical host URL: {loc}")
            continue
        path = urlparse(loc).path or "/"
        if path in sitemap_paths:
            continue
        sitemap_paths.add(path)
        target = resolve_file(files, path)
        if target is None:
            rep.error(f"sitemap loc missing from output: {path}")
            continue
        if target in MANAGED_KEYS and target.endswith(".html"):
            page_text = files[target].read_text(encoding="utf-8",
                                                errors="replace")
            if has_noindex(page_text):
                rep.error(f"sitemap lists noindex managed page: {path}")
    # Coverage: indexable self-canonical managed routes MUST appear.
    for rel in files:
        if rel not in MANAGED_KEYS or not rel.endswith(".html"):
            continue
        route = self_route(rel)
        if route == "/404.html":
            continue
        page_text = files[rel].read_text(encoding="utf-8", errors="replace")
        if has_noindex(page_text):
            continue
        canons = re.findall(r'<link rel="canonical" href="([^"]*)"', page_text)
        if not canons or canons[0] != base + route:
            continue  # alias or non-self canonical; check_metadata reports
        if route not in sitemap_paths:
            rep.error(f"sitemap: indexable managed route missing from "
                      f"sitemap: {route}")


def check_unmanaged(files: dict[str, Path], rep: Report) -> None:
    for rel in files:
        if not rel.endswith(".html"):
            continue
        if rel in MANAGED_KEYS or is_protected(rel):
            continue
        rep.warn(f"unmanaged content: {rel} (not in the managed route set; "
                 "not content-validated)")


def check_manifest(files: dict[str, Path], rep: Report) -> None:
    m = files.get("/.build-manifest.json")
    if not m:
        return
    try:
        manifest = json.loads(m.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        rep.error(f"build manifest unreadable: {exc}")
        return
    for entry in manifest.get("files", []):
        rel = "/" + entry["path"]
        p = files.get(rel)
        if not p:
            rep.error(f"manifest lists missing file: {entry['path']}")
            continue
        if entry.get("size") != p.stat().st_size:
            rep.error(f"manifest size mismatch: {entry['path']}")
            continue
        if entry.get("sha256"):
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if digest != entry["sha256"]:
                rep.error(f"manifest sha256 mismatch: {entry['path']}")


def run(public: Path, canonical_base: str | None = None) -> Report:
    rep = Report()
    if not public.exists():
        rep.error(f"public directory not found: {public}")
        return rep
    if canonical_base is None:
        site_path = ROOT / "site.json"
        if not site_path.is_file():
            rep.error("canonical base unknown: pass --base or restore site.json")
            return rep
        canonical_base = str(json.loads(
            site_path.read_text(encoding="utf-8"))["canonical_base"])
    files = load_public(public)
    if not files:
        rep.error("public output is empty")
        return rep
    check_metadata(files, rep, canonical_base)
    check_links(files, rep)
    check_css_refs(files, rep)
    check_leaks(files, rep)
    check_public_data(files, rep)
    check_search_index(files, rep)
    check_sitemap(files, rep, canonical_base)
    check_unmanaged(files, rep)
    check_manifest(files, rep)
    return rep


def main() -> int:
    ap = argparse.ArgumentParser(description="Scoped build validation gate")
    ap.add_argument("--public", default=str(ROOT / "public"))
    ap.add_argument("--base", default=None,
                    help="canonical base URL (default: from site.json)")
    args = ap.parse_args()
    rep = run(Path(args.public), canonical_base=args.base)
    for w in rep.warnings:
        print(f"WARN: {w}")
    for e in rep.errors:
        print(f"ERROR: {e}")
    print(f"validation: {'PASS' if rep.ok else 'FAIL'} "
          f"({len(rep.errors)} errors, {len(rep.warnings)} warnings)")
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
