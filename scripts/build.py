"""Insight Gaps — root-source packaging build (replaces the legacy content build).

GitHub Pages serves the repo ROOT (see docs/publication/PRODUCTION_DEPLOYMENT_LOCK.md),
so the root tree IS the deployment source of truth. This build packages an
EXPLICIT public allowlist from the root into public/ as a clean, verifiable
artifact for previews and gates. It never mirrors anything back into the
root and never writes DNS/hosting files (no wrangler/_redirects/_headers).

Fail-closed: every allowlisted path must exist on disk. A missing source
raises BuildError naming the path and no public/ is produced.

Allowlist (root-relative):
  * ALLOWLIST_ROUTES      — the 34 explicit public HTML routes (33 editorial
                            audit routes + analysis landing).
  * CONDITIONAL_ROUTES    — parent-owned routes packaged when present
                            (learn/index.html); absence is reported, not fatal.
  * ALLOWLIST_DIRS        — whole trees copied as-is (assets, claims, pagefind).
  * ALLOWLIST_FILES       — individual root files incl. search-index.json
                            (generated search index; REQUIRED — the build
                            fails until the parent generates it).
  * PUBLIC_DATA_FILES     — named approved public evidence datasets under
                            data/ ONLY; data/ is never copied recursively.
  * PROTECTED_VERBATIM    — analysis/property-preservation and preservation
                            trees copied byte-for-byte, never rewritten.
  * PUBLIC_SOURCE_FILES   — single-file exception to FORBIDDEN_TOP:
                            methods/analyze.py (protected analysis source)
                            may be packaged VERBATIM only when explicitly
                            referenced and listed here. Never edited.

Protected integrity: files under PROTECTED_VERBATIM (and PUBLIC_SOURCE_FILES)
are hashed against docs/redesign/baseline/protected.json when that baseline
is present; a mismatch fails the build BEFORE any copying. No client data is
read except hashing and byte-for-byte copying.

Safety (no destructive removal):
  * fresh         — public/ absent: staged dir is moved into place.
  * replace       — public/ exists and is build-owned (valid manifest):
                    old dir moved aside, staged dir moved in, old dir removed
                    only after the swap succeeds.
  * --incremental — files copied in without deleting anything; files present
                    in public/ but not produced by this build are reported as
                    "stale" in the manifest and on stdout.
  * A foreign public/ (no manifest) is never touched: BuildError.

Output safety: the build refuses BEFORE copying when --public is the source
root, an ancestor of the source root, the home directory or an ancestor of
it, a filesystem root, or any path inside the source root other than the
default public/. Explicit outputs must live outside the source root.

Staging: builds stage in a scratch temp dir (Hermes cache/scratch when
available, else a valid $TMPDIR, else the system temp) — never inside
public/ or the source root. Symlinks that escape the source root or point
into excluded trees are refused.

The manifest (public/.build-manifest.json) doubles as the ownership marker
and records per-file sha256/size — hashes are read back from the staged
output bytes — for determinism checks ("run twice and compare output
hashes").

Usage: python scripts/build.py [--root PATH] [--public PATH] [--incremental]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
MANIFEST_NAME = ".build-manifest.json"
MANIFEST_FORMAT = 1

# ---------------------------------------------------------------------------
# Explicit public allowlist (root is the source).
# ---------------------------------------------------------------------------

# Explicit public HTML routes copied from the root tree (34: the 33 original
# audit routes plus the analysis landing). All legacy/-best alternates are
# retained and expected to carry noindex robots meta.
ALLOWLIST_ROUTES = [
    "404.html",
    "about/index.html",
    "analysis/index.html",
    "archive/index.html",
    "contact/index.html",
    "corrections/index.html",
    "evidence/index.html",
    "in-progress/index.html",
    "index.html",
    "investigations/blood-routes-best/index.html",
    "investigations/blood-routes-story/index.html",
    "investigations/blood-routes-v2/index.html",
    "investigations/blood-routes/evidence/index.html",
    "investigations/blood-routes/index.html",
    "investigations/index.html",
    "investigations/the-impunity-machine-best/index.html",
    "investigations/the-impunity-machine-v2/index.html",
    "investigations/the-impunity-machine/detailed/index.html",
    "investigations/the-impunity-machine/evidence/index.html",
    "investigations/the-impunity-machine/index.html",
    "investigations/the-impunity-machine/methodology/index.html",
    "investigations/the-impunity-machine/tracker/index.html",
    "investigations/the-lead-belt-best/index.html",
    "investigations/the-lead-belt-v2/index.html",
    "investigations/the-lead-belt/evidence/index.html",
    "investigations/the-lead-belt/index.html",
    "investigations/the-lead-belt/methodology/index.html",
    "investigations/the-missing-variable/index.html",
    "methodology/index.html",
    "privacy/index.html",
    "search/index.html",
    "trust/ai-use/index.html",
    "trust/corrections/index.html",
    "trust/methodology/index.html",
]

# Parent-owned routes packaged when the file exists at the source root.
# Absence is reported on stdout and in the manifest (not a build failure):
# the new learn/index.html is created by the parent. When present it is
# automatically packaged and content-validated like any managed route.
CONDITIONAL_ROUTES = ["learn/index.html"]

# Whole trees copied as-is (static assets, claim registers, search bundle).
ALLOWLIST_DIRS = ["assets", "claims", "pagefind"]

# Individually approved public evidence datasets (never copy data/
# recursively). Coordinates/counts verified; bus names/operators null.
PUBLIC_DATA_FILES = [
    "BD-INV-001.csv",
    "BD-INV-002.csv",
    "BD-INV-003.csv",
    "blood_routes_accidents.json",
]

# Existing client exposure, preserved byte-for-byte — never rewritten.
# The original preservation/ tree (2 public HTML routes) is a protected
# baseline too.
PROTECTED_VERBATIM = ["analysis/property-preservation", "preservation"]

# Individual root site files. NOTE: nothing under assets/ belongs here —
# assets/ is copied as a whole tree; per-file duplicates of tree entries are
# a build config error. search-index.json is the generated search index and
# is REQUIRED (fail-closed until the parent generates it).
ALLOWLIST_FILES = [
    "ads.txt",
    "feed.xml",
    "llms.txt",
    "llms-full.txt",
    "robots.txt",
    "sitemap.xml",
    "search-index.json",
    "favicon.png",
    "HP_chain_swimlane.svg",
    "HP_curriculum_timeline.svg",
    "HP_gate_key_crest.svg",
    "HP_teaser_house_chain.svg",
    "HP_three_statuses_badge.svg",
    "CNAME",
    ".nojekyll",
]

# Single-file exception to FORBIDDEN_TOP. methods/analyze.py is protected
# analysis source: it may be packaged VERBATIM (never edited) only when a
# managed page actually references it. List "methods/analyze.py" here to
# enable; any other methods/ path remains refused.
PUBLIC_SOURCE_FILES: list[str] = []

# Defence in depth: even if an allowlist entry pointed here, these are never
# packaged — with the named exemptions above (approved data files, protected
# verbatim trees, the single methods/analyze.py exception). Repo/docs/private
# material and all unapproved data stay out of the artifact.
FORBIDDEN_TOP = {
    "data", "docs", "templates", "editorial", "scripts", "tests", ".git",
    "scratch", "backups", "methods", "preservation", "content", "config",
    "public", "__pycache__", ".github",
}
FORBIDDEN_FILES = {
    "wrangler.toml", "wrangler.jsonc", "cloudflare-pages.toml",
    "site.json", "AGENTS.md", "README.md", "LICENSE", "START_HERE.md",
    "MASTER_PLAN.md", "PRODUCTION_STATE_AUDIT.md", "requirements.txt",
    ".gitignore", ".gitattributes", ".env", "_redirects", "_headers",
}

# Protected-hash baseline (hashes only — no client data is read).
BASELINE_REL = "docs/redesign/baseline/protected.json"


class BuildError(Exception):
    pass


def sha256_hex(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _forbidden_exempt(rel: Path) -> bool:
    """Named exemptions to FORBIDDEN_TOP. Everything else stays excluded."""
    parts = rel.parts
    if not parts:
        return False
    if parts[0] == "data" and len(parts) == 2 and parts[1] in PUBLIC_DATA_FILES:
        return True
    if parts[0] in PROTECTED_VERBATIM:
        return True
    if (parts[0] == "methods" and len(parts) == 2
            and parts[1] == "analyze.py"
            and rel.as_posix() in PUBLIC_SOURCE_FILES):
        return True
    return False


def _guard_symlink(root: Path, p: Path) -> None:
    """Refuse symlinks that escape the source root or the public allowlist."""
    if not p.is_symlink():
        return
    target = p.resolve()
    try:
        rel = target.relative_to(root)
    except ValueError:
        raise BuildError(
            f"symlink escapes the source root (packaging refused): "
            f"{p.relative_to(root).as_posix()} -> {target}")
    if rel.parts and rel.parts[0] in FORBIDDEN_TOP and not _forbidden_exempt(rel):
        raise BuildError(
            f"symlink points into an excluded tree (packaging refused): "
            f"{p.relative_to(root).as_posix()} -> {rel.as_posix()}")


def _staging_base() -> Path | None:
    """Scratch dir for build staging. Prefer the Hermes cache scratch dir,
    then a valid $TMPDIR, else the system temp default."""
    local = os.environ.get("LOCALAPPDATA")
    if local:
        scratch = Path(local) / "hermes" / "cache" / "scratch"
        if scratch.is_dir():
            return scratch
    tmp = os.environ.get("TMPDIR")
    if tmp:
        p = Path(tmp)
        if p.is_dir():
            return p
    return None


def _check_output_safe(root: Path, public: Path) -> None:
    """Refuse unsafe output targets BEFORE any copying or staging."""
    root = root.resolve()
    public = public.resolve(strict=False)
    if root.is_relative_to(public):
        raise BuildError(
            f"unsafe output dir: {public} is the source root or an ancestor "
            f"of it; refusing to stage build output over source")
    home = Path.home().resolve()
    if public == home or home.is_relative_to(public):
        raise BuildError(
            f"unsafe output dir: {public} is the home directory or an "
            f"ancestor of it")
    if public == public.parent:
        raise BuildError(
            f"unsafe output dir: {public} is a filesystem root")
    if public.is_relative_to(root) and public != root / "public":
        raise BuildError(
            f"unsafe output dir: {public} is inside the source root; the only "
            f"output allowed inside the source root is {root / 'public'}")


def verify_protected_baseline(root: Path) -> tuple[bool, int]:
    """Hash protected verbatim files against the recorded baseline (hashes
    only). Returns (baseline_present, files_checked). Fails the build before
    copying when a protected file no longer matches its baseline hash."""
    b = root / BASELINE_REL
    if not b.is_file():
        return False, 0
    try:
        baseline = json.loads(b.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildError(f"protected baseline unreadable: {BASELINE_REL}: {exc}")
    checked = 0

    def check_rel(rel: str, path: Path) -> None:
        nonlocal checked
        entry = baseline.get(rel)
        if not isinstance(entry, dict) or not entry.get("tracked"):
            return
        want = entry.get("sha256")
        if not isinstance(want, str):
            return
        checked += 1
        if sha256_hex(path) != want:
            raise BuildError(
                f"protected file hash changed since baseline: {rel} "
                f"(packaging refused; restore the protected file before "
                f"rebuilding)")

    for d in PROTECTED_VERBATIM:
        for p in (root / d).rglob("*"):
            if p.is_file() and not p.is_symlink():
                check_rel(p.relative_to(root).as_posix(), p)
    for rel in PUBLIC_SOURCE_FILES:
        check_rel(rel, root / rel)
    return True, checked


def collect_plan(root: Path) -> tuple[list[Path], list[str]]:
    """Resolve the explicit allowlist into concrete source files. Fail-closed."""
    out: list[Path] = []
    seen: set[Path] = set()
    missing_conditional: list[str] = []

    def add(src: Path, what: str) -> None:
        if not src.is_file():
            raise BuildError(f"allowlisted source missing: {what}")
        _guard_symlink(root, src)
        res = src.resolve()
        if res in seen:
            raise BuildError(f"allowlist config error: duplicate source {what}")
        seen.add(res)
        out.append(src)

    for rel in ALLOWLIST_ROUTES + ALLOWLIST_FILES + list(PUBLIC_SOURCE_FILES):
        parts = Path(rel).parts
        if parts and parts[0] in ALLOWLIST_DIRS:
            raise BuildError(
                f"allowlist config error: {rel} duplicates whole-tree entry "
                f"{parts[0]}/; remove the per-file duplicate")
        if parts and parts[0] in PROTECTED_VERBATIM:
            raise BuildError(
                f"allowlist config error: {rel} duplicates protected "
                f"verbatim tree {parts[0]}/; remove the per-file duplicate")
        if parts and parts[0] == "data":
            raise BuildError(
                f"allowlist config error: {rel} is under data/; data files "
                f"must be listed in PUBLIC_DATA_FILES only")
        add(root / rel, rel)
    for rel in CONDITIONAL_ROUTES:
        src = root / rel
        if src.is_file():
            add(src, rel)
        else:
            missing_conditional.append(rel)
    for d in ALLOWLIST_DIRS:
        src = root / d
        if not src.is_dir():
            raise BuildError(f"allowlisted directory missing: {d}/")
        _guard_symlink(root, src)
        for p in src.rglob("*"):
            _guard_symlink(root, p)
            if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
                res = p.resolve()
                if res not in seen:
                    seen.add(res)
                    out.append(p)
    for rel in PUBLIC_DATA_FILES:
        add(root / "data" / rel, f"data/{rel}")
    for d in PROTECTED_VERBATIM:
        src = root / d
        if not src.is_dir():
            raise BuildError(f"protected tree missing: {d}/")
        _guard_symlink(root, src)
        for p in src.rglob("*"):
            _guard_symlink(root, p)
            if p.is_file():
                res = p.resolve()
                if res not in seen:
                    seen.add(res)
                    out.append(p)
    return out, missing_conditional


def stage_build(root: Path, staging: Path) -> tuple[dict[str, Path], list[str]]:
    """Copy the allowlist into a fresh staging dir (verbatim copies)."""
    out: dict[str, Path] = {}
    files, missing_conditional = collect_plan(root)

    def place(src: Path) -> None:
        rel = src.relative_to(root)
        if rel.parts and rel.parts[0] in FORBIDDEN_TOP and not _forbidden_exempt(rel):
            raise BuildError(f"forbidden source path (excluded top-level): {rel.as_posix()}")
        if rel.name in FORBIDDEN_FILES:
            raise BuildError(f"forbidden source file: {rel.as_posix()}")
        dst = staging / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        out[rel.as_posix()] = dst

    for src in files:
        place(src)
    return out, missing_conditional


def is_owned(public: Path) -> bool:
    """True iff public/ carries a valid build manifest (we created it)."""
    m = public / MANIFEST_NAME
    if not m.is_file():
        return False
    try:
        data = json.loads(m.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (isinstance(data, dict)
            and data.get("format") == MANIFEST_FORMAT
            and isinstance(data.get("files"), list)
            and data.get("mode") in ("fresh", "replace", "incremental"))


def load_file_index(d: Path) -> set[str]:
    return {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}


def make_manifest(files: dict[str, Path], stale: list[str], mode: str,
                  root: Path, missing_conditional: list[str],
                  baseline: tuple[bool, int]) -> dict:
    return {
        "format": MANIFEST_FORMAT,
        "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_root": str(root),
        "mode": mode,
        "allowlist": {
            "routes": ALLOWLIST_ROUTES,
            "conditional_routes": CONDITIONAL_ROUTES,
            "dirs": ALLOWLIST_DIRS,
            "files": ALLOWLIST_FILES,
            "public_data": PUBLIC_DATA_FILES,
            "protected_verbatim": PROTECTED_VERBATIM,
            "public_source_files": list(PUBLIC_SOURCE_FILES),
        },
        "conditional_missing": missing_conditional,
        "protected_baseline": baseline[0],
        "protected_baseline_checked": baseline[1],
        "excluded_top_level": sorted(FORBIDDEN_TOP),
        "files": [
            {"path": rel, "sha256": sha256_hex(p), "size": p.stat().st_size}
            for rel, p in sorted(files.items())
        ],
        "stale": stale,
    }


def build(root: Path = ROOT, public: Path = PUBLIC,
          incremental: bool = False) -> dict:
    """Package the explicit allowlist into public/ (safe staging + swap).

    Returns the written manifest dict. Raises BuildError fail-closed; a
    failed build leaves no partial public/ and never touches foreign files
    or the source root.
    """
    root = root.resolve()
    if not root.is_dir():
        raise BuildError(f"source root not found: {root}")
    public = public.resolve(strict=False)
    _check_output_safe(root, public)
    baseline = verify_protected_baseline(root)
    staging = Path(tempfile.mkdtemp(prefix="ig-build-staging-",
                                    dir=_staging_base()))
    mode = "fresh"
    prev: set[str] = set()
    try:
        files, missing_conditional = stage_build(root, staging)
        if public.exists():
            if incremental:
                prev = load_file_index(public)
                mode = "incremental"
            elif is_owned(public):
                prev = load_file_index(public)
                mode = "replace"
            else:
                raise BuildError(
                    f"{public} exists but is not build-owned "
                    f"(no valid {MANIFEST_NAME}); refusing to replace it. "
                    "Remove it manually or rerun with --incremental.")
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    public.parent.mkdir(parents=True, exist_ok=True)
    new = {p.relative_to(staging).as_posix(): p
           for p in staging.rglob("*") if p.is_file()}
    stale = sorted(prev - set(new) - {MANIFEST_NAME})
    manifest = make_manifest(new, stale, mode, root,
                             missing_conditional, baseline)
    (staging / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    if mode == "incremental" and public.exists():
        # Copy in without deleting anything; report stale via manifest.
        for rel, src in sorted(new.items()):
            dst = public / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        (public / MANIFEST_NAME).write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        shutil.rmtree(staging, ignore_errors=True)
        return manifest

    # Fresh or replace: swap staging into place; only remove the old owned
    # output after the swap has succeeded.
    old = None
    if public.exists():
        old = public.with_name(public.name + ".old-" + str(uuid.uuid4())[:8])
        try:
            public.rename(old)
        except OSError as exc:
            shutil.rmtree(staging, ignore_errors=True)
            raise BuildError(f"could not move existing public/ aside: {exc}")
    try:
        os.replace(staging, public)
    except OSError as exc:
        if old is not None and old.exists() and not public.exists():
            try:
                old.rename(public)
            except OSError:
                pass
        shutil.rmtree(staging, ignore_errors=True)
        raise BuildError(f"could not move staged build into place: {exc}")
    if old is not None:
        shutil.rmtree(old, ignore_errors=True)
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Package the explicit root public allowlist into public/")
    ap.add_argument("--root", default=str(ROOT),
                    help="source root (default: repo root)")
    ap.add_argument("--public", default=str(PUBLIC),
                    help="output directory (default: public/; explicit "
                         "outputs must live outside the source root)")
    ap.add_argument("--incremental", action="store_true",
                    help="copy without deleting; report stale files via manifest")
    args = ap.parse_args(argv)
    try:
        manifest = build(Path(args.root), Path(args.public),
                         incremental=args.incremental)
    except BuildError as exc:
        print(f"[-] build failed: {exc}")
        return 1
    print(f"[+] build ({manifest['mode']}): {len(manifest['files'])} files "
          f"-> {args.public}")
    if manifest.get("conditional_missing"):
        print(f"    pending parent-owned routes (packaged when present): "
              f"{', '.join(manifest['conditional_missing'])}")
    if manifest.get("protected_baseline"):
        print(f"    protected baseline verified: "
              f"{manifest['protected_baseline_checked']} files hash-matched")
    if manifest["stale"]:
        print(f"    stale files (present but not produced by this build): "
              f"{', '.join(manifest['stale'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
