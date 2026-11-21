#!/usr/bin/env python3
"""Insight Gaps route + build audit (read-only).

Produces docs/redesign/research/route-inventory.json and audit-tools/ledger.json.
Reads tracked files from `git ls-files`. Protected analysis/ and preservation/
trees are inventoried metadata-only (path + size) — contents never read.
No writes outside docs/redesign/research/. No git state changes.
"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path("C:/Users/ah_an/OneDrive/Desktop/insightgaps/insightgaps.github.io")
RESEARCH = ROOT / "docs" / "redesign" / "research"
TOOLS = RESEARCH / "audit-tools"
INVENTORY_PATH = RESEARCH / "route-inventory.json"
LEDGER_PATH = TOOLS / "ledger.json"

EXCLUDE_DIRS = {"templates", "docs", "tests", "scripts", "scratch"}
PROTECTED_PREFIXES = ("analysis/", "preservation/")

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.I | re.S)
CANON_RE = re.compile(r'<link[^>]+rel=["\']?canonical["\']?[^>]*>', re.I)
HREF_ATTR_RE = re.compile(r"""(?:href|src|action|content)\s*=\s*["']([^"']+)["']""", re.I)
REF_ATTR_RE = re.compile(r"""(?:href|src|action)\s*=\s*["']([^"']+)["']""", re.I)
CSS_RE = re.compile(r'<link[^>]+rel=["\']?stylesheet["\']?[^>]*>', re.I)
SCRIPT_SRC_RE = re.compile(r"<script[^>]+src\s*=\s*[\"']([^\"']+)[\"']", re.I)
FORM_RE = re.compile(r"<form[^>]*>", re.I)
META_REFRESH_RE = re.compile(
    r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]*>', re.I
)
META_NAME_RE = re.compile(
    r'<meta[^>]+name=["\']([^"\']+)["\'][^>]+content=["\']([^"\']*)["\'][^>]*>', re.I
)
META_PROP_RE = re.compile(
    r'<meta[^>]+property=["\']([^"\']+)["\'][^>]+content=["\']([^"\']*)["\'][^>]*>', re.I
)
FETCH_RE = re.compile(r"fetch\s*\(\s*[\"']([^\"']+)[\"']", re.I)
PAGEFIND_RE = re.compile(r"pagefind", re.I)
ZERO_STATE_RE = re.compile(
    r"zero-state|no results|no investigations|nothing found|coming soon|under construction",
    re.I,
)


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=str(ROOT), capture_output=True, text=True, check=True
    )
    return [l for l in out.stdout.splitlines() if l.strip()]


def classify(path: str) -> str:
    """protected | excluded | public_html | public_asset"""
    top = path.split("/")[0]
    if top in EXCLUDE_DIRS:
        return "excluded"
    if path.startswith(PROTECTED_PREFIXES):
        return "protected"
    if path.endswith(".html"):
        return "public_html"
    return "public_asset"


def strip_frag(url: str) -> str:
    return url.split("#", 1)[0].split("?", 1)[0]


def resolve_local(path: str, ref: str) -> str | None:
    """Resolve an internal ref to a repo-relative path, else None."""
    ref = strip_frag(ref).strip()
    if not ref or ref.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
        return None
    if ref.startswith("//"):
        return None  # protocol-relative external
    if ref == "/":
        return "index.html"
    if ref.startswith("/"):
        resolved = ref.lstrip("/")
    else:
        base = str(Path(path).parent).replace("\\", "/")
        parts = (base + "/" + ref).split("/") if base != "." else ref.split("/")
        stack: list[str] = []
        for p in parts:
            if p in ("", "."):
                continue
            if p == "..":
                if stack:
                    stack.pop()
                continue
            stack.append(p)
        resolved = "/".join(stack)
    return resolved


def route_uri(p: str) -> str:
    if p == "index.html":
        return "/"
    if p.endswith("/index.html"):
        return "/" + p[: -len("index.html")]
    return "/" + p


def route_to_file(routes: set[str], ref: str) -> bool:
    """Does a site-relative path resolve to a tracked file or index route?"""
    f = resolve_local("index.html", ref)
    if f is None:
        return False
    if f in routes:
        return True
    if f.endswith("/"):
        return f + "index.html" in routes
    # bare route -> dir/index.html (GitHub Pages pretty URL)
    if f + "/index.html" in routes:
        return True
    if f.endswith(".html"):
        return f[:-5] + "/index.html" in routes
    return False


def parse_page(path: str, text: str) -> dict:
    rec: dict = {"path": path, "title": None, "canonical": None, "h1": [],
                 "meta": {}, "og": {}, "css": [], "js": [], "inline_js": False,
                 "forms": [], "meta_refresh": None, "local_refs": [],
                 "external_links": [], "fetches": [], "pagefind": False,
                 "zero_state_markers": []}
    m = TITLE_RE.search(text)
    if m:
        rec["title"] = re.sub(r"\s+", " ", m.group(1)).strip()[:300]
    for h in H1_RE.findall(text)[:5]:
        rec["h1"].append(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).strip()[:200])
    cm = CANON_RE.search(text)
    if cm:
        hm = HREF_ATTR_RE.search(cm.group(0))
        rec["canonical"] = hm.group(1) if hm else None
    for t in CSS_RE.findall(text):
        hm = HREF_ATTR_RE.search(t)
        if hm:
            rec["css"].append(hm.group(1))
    for s in SCRIPT_SRC_RE.findall(text):
        rec["js"].append(s)
    if re.search(r"<script(?![^>]*src)[^>]*>", text, re.I):
        rec["inline_js"] = True
    for f in FORM_RE.findall(text):
        am = re.search(r'action\s*=\s*["\']([^"\']*)["\']', f, re.I)
        mm = re.search(r'method\s*=\s*["\']([^"\']*)["\']', f, re.I)
        rec["forms"].append({"action": am.group(1) if am else "",
                             "method": (mm.group(1) if mm else "get").upper()})
    mr = META_REFRESH_RE.search(text)
    if mr:
        cm_ = re.search(r'content\s*=\s*["\']([^"\']+)["\']', mr.group(0), re.I)
        rec["meta_refresh"] = cm_.group(1) if cm_ else True
    for mm in META_NAME_RE.findall(text):
        rec["meta"][mm[0].lower()] = mm[1][:300]
    for mp in META_PROP_RE.findall(text):
        rec["og"][mp[0].lower()] = mp[1][:300]
    rec["pagefind"] = bool(PAGEFIND_RE.search(text))
    for zm in ZERO_STATE_RE.findall(text):
        rec["zero_state_markers"].append(zm)
    for f in FETCH_RE.findall(text):
        rec["fetches"].append(f)
    # refs
    for attr in REF_ATTR_RE.findall(text):
        a = attr.strip()
        if not a or a.startswith(("#",)):
            continue
        if a.startswith(("http://", "https://", "//")):
            host = urlparse(a if "//" in a else "//" + a).netloc
            if host and host not in ("www.insightgaps.com", "insightgaps.com"):
                rec["external_links"].append(a)
            continue
        if a.startswith(("mailto:", "tel:", "data:", "javascript:")):
            continue
        rec["local_refs"].append(a)
    # dedupe
    rec["css"] = sorted(set(rec["css"]))
    rec["js"] = sorted(set(rec["js"]))
    rec["external_links"] = sorted(set(rec["external_links"]))
    rec["local_refs"] = sorted(set(rec["local_refs"]))
    rec["fetches"] = sorted(set(rec["fetches"]))
    rec["zero_state_markers"] = sorted(set(rec["zero_state_markers"]))
    return rec


def route_type(p: str) -> str:
    if p == "index.html":
        return "home"
    if p == "404.html":
        return "error-404"
    parts = p.split("/")
    if parts[0] == "trust":
        return "trust"
    if parts[0] == "investigations":
        if len(parts) == 2:
            return "investigations-index"
        if len(parts) == 3:
            if parts[2].endswith(("-v2", "-best", "-story")):
                return "investigation-alt"
            return "investigation"
        return "investigation-subpage"
    return parts[0]


def main() -> int:
    tracked = tracked_files()
    tracked_set = set(tracked)
    classes = {"public_html": [], "public_asset": [], "protected": [], "excluded": []}
    for p in tracked:
        classes[classify(p)].append(p)

    public_routes = classes["public_html"]
    route_set = set(public_routes)
    records = []
    broken_by_page: dict[str, list[str]] = {}
    for p in public_routes:
        fp = ROOT / p
        text = fp.read_text(encoding="utf-8", errors="replace")
        rec = parse_page(p, text)
        broken = []
        for ref in rec["local_refs"] + rec["fetches"]:
            res = resolve_local(p, ref)
            if res is None:
                continue
            # allow refs that map to a route (dir/index.html) or a file
            if res in tracked_set:
                continue
            if res.endswith("/") and (res + "index.html") in tracked_set:
                continue
            if (res + "/index.html") in tracked_set:
                continue
            if res.endswith(".html") and (res[:-5] + "/index.html") in tracked_set:
                continue
            if res.endswith("/") and res[:-1] in tracked_set:  # /about/ -> about? not a file; skip
                pass
            broken.append(ref)
        rec["broken_local_refs"] = sorted(set(broken))
        records.append(rec)
        if broken:
            broken_by_page[p] = rec["broken_local_refs"]
        rec["type"] = route_type(p)
        rec["uri"] = route_uri(p)
        rec["expected_canonical"] = "https://www.insightgaps.com" + route_uri(p)
        rec["canonical_mismatch"] = bool(
            rec["canonical"] and rec["canonical"].rstrip("/") != rec["expected_canonical"].rstrip("/")
        )
        rec["og_image_absolute"] = bool(
            rec["og"].get("og:image", "").startswith("https://")
        )
        rec["noindex"] = "noindex" in rec["meta"].get("robots", "").lower() or "noindex" in (
            rec.get("meta", {}).get("robots", "")
        ).lower()
    records_by_path = {r["path"]: r for r in records}

    # sitemap cross-check
    sitemap = ROOT / "sitemap.xml"
    sm_urls: list[str] = []
    if sitemap.exists():
        sm_text = sitemap.read_text(encoding="utf-8", errors="replace")
        sm_urls = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sm_text)
    sitemap_uris = {u.replace("https://www.insightgaps.com", "") or "/" for u in sm_urls}
    route_uris = {route_uri(p) for p in route_set}
    # include protected html routes in route universe (live public pages)
    for p in classes["protected"]:
        if p.endswith(".html"):
            route_uris.add(route_uri(p))

    # investigations.json cross-check (list of 3)
    inv_raw = []
    ij = ROOT / "data" / "investigations.json"
    if ij.exists():
        try:
            inv_raw = json.loads(ij.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError as e:
            inv_raw = {"_error": str(e)}
    inv_items = inv_raw if isinstance(inv_raw, list) else inv_raw.get("investigations", [])
    inv_missing = []
    for i in inv_items:
        if isinstance(i, dict):
            url = i.get("url", "/investigations/" + str(i.get("slug", "")) + "/")
            if not route_to_file(route_set, url):
                inv_missing.append({"id": i.get("id"), "url": url})

    # site.json nav cross-check
    site_json = json.loads((ROOT / "site.json").read_text(encoding="utf-8", errors="replace"))
    nav_broken = []
    for group in ("nav", "footer_nav"):
        for item in site_json.get(group, []):
            href = item.get("href", "")
            if href.startswith("/") and not route_to_file(route_set, href):
                nav_broken.append({"group": group, "href": href})

    # feed.xml entries
    feed = ROOT / "feed.xml"
    feed_entries = []
    if feed.exists():
        feed_entries = re.findall(
            r"<entry>.*?<link[^>]+href=[\"']([^\"']+)[\"']",
            feed.read_text(encoding="utf-8", errors="replace"), re.S,
        )
    feed_broken = [link for link in feed_entries if not route_to_file(route_set, link.replace("https://www.insightgaps.com", ""))]

    # protected metadata-only inventory
    protected_meta = [
        {"path": p, "size_bytes": (ROOT / p).stat().st_size}
        for p in sorted(classes["protected"])
    ]

    # missing build sources
    missing_sources = [
        f for f in ("content", "config", "corrections.log.jsonl", "public")
        if not (ROOT / f).exists()
    ]

    # legacy/alternate route detection
    legacy = [p for p in public_routes if re.search(r"(v2|-best|-story|/detailed/|/tracker/)", p)]
    dupes = {"root_corrections": "corrections/index.html" in route_set and "trust/corrections/index.html" in route_set,
             "root_methodology": "methodology/index.html" in route_set and "trust/methodology/index.html" in route_set}

    # computed audit findings
    def html_refs(regex: str) -> list[str]:
        hits = []
        for p in route_set:
            text = (ROOT / p).read_text(encoding="utf-8", errors="replace")
            if re.search(regex, text):
                hits.append(p)
        return hits

    pagefind_files = [p for p in classes["public_asset"] if p.startswith("pagefind/")]
    pagefind_index_present = any(
        p.endswith((".wasm", ".pf_meta")) or "/fragment/" in p or "pagefind-index" in p
        for p in pagefind_files
    )
    nojs_scenes = {}
    for p in route_set:
        if not p.startswith("investigations/"):
            continue
        text = (ROOT / p).read_text(encoding="utf-8", errors="replace")
        if "boat-scene" in text:
            nojs_scenes[p] = {
                "active_initial": text.count("boat-scene is-active"),
                "inactive_initial": text.count("boat-scene is-inactive"),
                "noscript_fallback": "<noscript" in text,
            }
    alt_routes = [p for p in legacy if route_type(p) != "investigation-subpage" or "-v2" in p or "-best" in p or "-story" in p]
    indexable_alts = []
    for p in alt_routes:
        text = (ROOT / p).read_text(encoding="utf-8", errors="replace")
        if "noindex" not in text.lower():
            indexable_alts.append(p)
    trust_hash = {}
    for p in ("corrections/index.html", "trust/corrections/index.html",
              "methodology/index.html", "trust/methodology/index.html"):
        trust_hash[p] = hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
    audit_findings = {
        "search_pagefind": {
            "search_page_refs": ["/_pagefind/pagefind-ui.css", "/_pagefind/pagefind-ui.js"],
            "repo_bundle_dir": "pagefind/ (no underscore)",
            "pagefind_index_present": pagefind_index_present,
            "package_json": (ROOT / "package.json").exists(),
            "note": "search/index.html loads /_pagefind/* (404 live); repo ships /pagefind/*; no index fragments; npm run search:index cannot run (no package.json)",
        },
        "analysis_nav_404": nav_broken,
        "trust_route_duplication": {
            "root_vs_trust_sha256": trust_hash,
            "note": "trust/corrections+trust/methodology are byte-identical to root copies; canonicals point at root paths",
        },
        "nojs_cinematic_scenes": nojs_scenes,
        "legacy_alt_routes_indexable": indexable_alts,
        "theme_toggle_orphan": {
            "referenced_by": html_refs(r"theme-toggle"),
            "file": "theme-toggle.js (tracked at root)",
        },
        "contact_mechanism": {
            "forms": sum(len(r["forms"]) for r in records if r["path"] == "contact/index.html"),
            "mailto": bool(re.search(r"mailto:", (ROOT / "contact/index.html").read_text(encoding="utf-8", errors="replace"))),
            "note": "text-only email in prose; no form, no backend, no mailto link",
        },
        "unlinked_public_routes": sorted(
            {
                p for p in route_set
                if p not in ("index.html", "404.html")
                and not any(
                    (t == p) or (t.rstrip("/") + "/index.html" == p) or (t + "index.html" == p)
                    for q in route_set
                    for r in records_by_path[q]["local_refs"]
                    for t in [resolve_local(q, r)] if t
                )
            }
        ),
        "hosting_metadata_conflict": {
            "site_json_hosting_note": site_json.get("hosting_note"),
            "wrangler_toml": "Cloudflare Pages (git-integrated)",
            "deployment_lock": "GitHub Pages root, CNAME www.insightgaps.com (per docs/publication/PRODUCTION_DEPLOYMENT_LOCK.md)",
            "cname": (ROOT / "CNAME").read_text(encoding="utf-8").strip(),
        },
        "evidence_owner_held_datasets": {
            "build_script_known_missing": sorted(
                {"BD-INV-002_Master_Evidence_File.xlsx",
                 "BD-INV-003_LeadBelt_MasterDataset_v5.csv",
                 "BD-INV-003_LeadBelt_MasterDataset_v5.xlsx",
                 "PP-ANA-001_PropertyPreservation_MasterDataset.xlsx"}
            ),
            "note": "absent from repo by design (owner-held); replication command in lead-belt methodology cites one",
        },
    }
    inventory = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "repo_root": str(ROOT),
        "audit_findings": audit_findings,
        "counts": {
            "total_tracked_files": len(tracked),
            "public_html_routes": len(public_routes),
            "public_assets": len(classes["public_asset"]),
            "protected_files": len(classes["protected"]),
            "protected_html": sum(1 for p in classes["protected"] if p.endswith(".html")),
            "excluded_files": len(classes["excluded"]),
            "sitemap_urls": len(sm_urls),
            "broken_local_ref_pages": len(broken_by_page),
        },
        "exclusions": sorted(classes["excluded"]),
        "routes": records,
        "protected_tree_metadata_only": protected_meta,
        "legacy_alternate_routes": legacy,
        "duplicate_trust_routes": dupes,
        "missing_build_sources": missing_sources,
        "manifest_checks": {
            "sitemap_urls_without_file": sorted(sitemap_uris - route_uris),
            "routes_missing_from_sitemap": sorted(route_uris - sitemap_uris),
            "investigation_items": len(inv_items),
            "investigation_routes_missing": inv_missing,
            "nav_links_broken": nav_broken,
            "feed_entries": len(feed_entries),
            "feed_links_broken": feed_broken,
        },
        "dirty_files_sha256": {
            p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
            for p in (
                "assets/css/style.css",
                "assets/js/scrollytelling.js",
                "investigations/the-lead-belt/index.html",
                "investigations/the-missing-variable/index.html",
            )
        },
    }
    TOOLS.mkdir(parents=True, exist_ok=True)
    INVENTORY_PATH.write_text(json.dumps(inventory, indent=2, ensure_ascii=False), encoding="utf-8")
    ledger = {
        "generated_utc": inventory["generated_utc"],
        "method": "git ls-files + stdlib parse of public routes; protected tree metadata-only",
        "counts": inventory["counts"],
        "broken_local_ref_pages": {k: v for k, v in sorted(broken_by_page.items())},
    }
    LEDGER_PATH.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"counts": inventory["counts"],
                      "legacy": legacy, "dupes": dupes,
                      "missing_sources": missing_sources,
                      "broken_local_ref_pages": broken_by_page,
                      "manifest": {k: v for k, v in inventory["manifest_checks"].items()},
                      "inventory_bytes": INVENTORY_PATH.stat().st_size},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
