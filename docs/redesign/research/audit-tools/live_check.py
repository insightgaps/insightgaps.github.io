#!/usr/bin/env python3
"""Live HTTP probe of the published site (read-only GET/HEAD, no git ops).

Merges a "live_checks" section into route-inventory.json.
Probes: every sitemap.xml URL + targeted known-suspect paths.
"""
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("C:/Users/ah_an/OneDrive/Desktop/insightgaps/insightgaps.github.io")
RESEARCH = ROOT / "docs" / "redesign" / "research"
INV = RESEARCH / "route-inventory.json"
BASE = "https://www.insightgaps.com"
TARGETED = [
    "/analysis/",
    "/trust/methodology/",
    "/trust/ai-use/",
    "/trust/corrections/",
    "/privacy/",
    "/preservation/",
    "/in-progress/",
    "/404.html",
    "/_pagefind/pagefind-ui.css",
    "/_pagefind/pagefind-ui.js",
    "/pagefind/pagefind.js",
    "/pagefind/pagefind-entry.json",
    "/theme-toggle.js",
    "/feed.xml",
    "/robots.txt",
    "/llms.txt",
    "/assets/css/style.css",
    "/assets/js/scrollytelling.js",
    "/data/investigations.json",
    "/claims/BD-INV-001.json",
]


def probe(url: str) -> dict:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "insightgaps-audit/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return {"url": url, "status": r.status, "ok": r.status < 400}
    except urllib.error.HTTPError as e:
        return {"url": url, "status": e.code, "ok": False}
    except Exception as e:
        return {"url": url, "status": None, "ok": False, "error": type(e).__name__}


def main() -> int:
    inv = json.loads(INV.read_text(encoding="utf-8"))
    sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8", errors="replace")
    urls = sorted({u if u.startswith("http") else BASE + u for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sm)})
    urls += [BASE + t for t in TARGETED]
    results = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(probe, u) for u in urls]
        for f in as_completed(futs):
            results.append(f.result())
    results.sort(key=lambda r: r["url"])
    failures = [r for r in results if not r["ok"]]
    inv["live_checks"] = {
        "probed_utc": datetime.now(timezone.utc).isoformat(),
        "method": "HTTP HEAD to https://www.insightgaps.com (GitHub Pages per deployment lock)",
        "urls_probed": len(results),
        "failures": failures,
    }
    INV.write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"probed {len(results)} URLs, failures: {len(failures)}")
    for r in failures:
        print("  ", r["status"], r["url"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
