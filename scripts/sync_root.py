"""sync_root — architecture report (root is the deployment source).

History: an earlier Cloudflare Pages setup served the repo root while the
build wrote public/, so this script mirrored public/ back into the root.
That inversion was dangerous: --clean once deleted tracked SOURCE files.

Current architecture (docs/publication/PRODUCTION_DEPLOYMENT_LOCK.md):
GitHub Pages serves the repo ROOT directly. The root IS the source of truth;
scripts/build.py packages an explicit public allowlist into public/ as a
verifiable artifact. There is nothing to mirror from public/ into the root,
and any root deletion would delete source files.

Behavior:
  * default (sync)  — prints the architecture report, performs NO writes,
                      exits 0.
  * --clean         — REFUSES (exit 2): deleting root paths would delete
                      tracked source. Run `git status`/`git ls-files` and
                      remove files explicitly if a mirror ever needs undoing.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"

REPORT = """Insight Gaps root-source architecture
========================================
- Deployment: GitHub Pages serves the repo root (main, /(root)).
- The root tree IS the site source; scripts/build.py packages an explicit
  public allowlist into public/ for previews and gates.
- Nothing is mirrored from public/ into the root; running this script
  performs no writes, so root source can never be clobbered here.
- --clean is refused: deleting root paths deletes source. Undo a mirror by
  reviewing `git ls-files` and removing files explicitly, never wholesale.
"""


def sync() -> int:
    """Default: report the architecture and no-op (never clobber root source)."""
    print(REPORT)
    return 0


def clean() -> int:
    """--clean: refuse. Root deletions would delete tracked source files."""
    print(REPORT)
    print("[!] --clean REFUSED: the repo root holds tracked source files "
          "(see DANGER NOTE for the 2026-09-03 source deletion). "
          "Nothing was deleted. Remove mirrored output explicitly after "
          "verifying every path against `git ls-files`.")
    return 2


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Root-source architecture report (no-op; refuses --clean)")
    ap.add_argument("--clean", action="store_true",
                    help="refused: never delete root paths wholesale")
    args = ap.parse_args(argv)
    return clean() if args.clean else sync()


if __name__ == "__main__":
    sys.exit(main())
