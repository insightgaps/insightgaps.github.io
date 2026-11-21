# Skills Application Ledger: Design & Web-Quality Source Material for the Site Rebuild

Date: 2026-11-17 · Scope: research review only · Status: **collected reference, nothing installed**

Nothing in this review was installed and no Hermes profile was changed. A global catalog
install of these skills was attempted earlier and the approval window closed; per the
user's instruction that is not re-attempted or bypassed.[1] Everything below was fetched
read-only from public GitHub as project research data, pinned to exact commits, license-checked,
and saved under `research/skill-sources/`.[1] Where this doc says a skill "adds" something, it means
the downloaded text is useful as doctrine/checklist material to apply manually — not that the
skill is active in the agent.

## 1. Collected inventory (pinned, licensed, on disk)

All raw files fetched at pinned commit SHAs via `raw.githubusercontent.com`. Three upstream repos
were inspected: anthropics/skills[1], addyosmani/web-quality-skills[6], and pbakaus/impeccable[13].
Local copies live in `research/skill-sources/`.

| Skill | Source repo | Commit (pinned) | License | Files saved | Size |
|---|---|---|---|---|---|
| frontend-design | anthropics/skills | `e4bb5d96…` | Apache-2.0[3] | SKILL.md, LICENSE.txt | 71 lines[2] |
| webapp-testing | anthropics/skills | `e4bb5d96…` | Apache-2.0[5] | SKILL.md, LICENSE.txt, `with_server.py` (inspected, not executed) | 95 lines[4] |
| accessibility | addyosmani/web-quality-skills | `afa8da94…` | MIT[12] | SKILL.md | 464 lines[7] |
| performance | addyosmani/web-quality-skills | `afa8da94…` | MIT[12] | SKILL.md | 399 lines[8] |
| core-web-vitals | addyosmani/web-quality-skills | `afa8da94…` | MIT[12] | SKILL.md | 228 lines[9] |
| seo | addyosmani/web-quality-skills | `afa8da94…` | MIT[12] | SKILL.md | 409 lines[10] |
| web-quality-audit | addyosmani/web-quality-skills | `afa8da94…` | MIT[12] | SKILL.md | 209 lines[11] |
| impeccable | pbakaus/impeccable | `d41d9860…` | Apache-2.0[19] | SKILL.md (.hermes variant), references: audit, polish, layout, critique-rubric | 88 + 150 + 105 + 84 + 496 lines[14][15][16][17][18] |

Totals: **8 SKILL.md files + 4 license files + 1 README + 1 script = 14 fetched files, ~2,200 lines**
(3 GitHub tree manifests and the citation ledger are also on disk under `skill-sources/`).
Not fetched (available on demand at the same SHAs): wqs's 12 `references/` files and impeccable's
~58 other `reference/` files plus its `scripts/` engine directory.

## 2. Vetting flags (telemetry / secrets / unsupported tools / unsafe claims)

- **No telemetry, secret access, or credential handling found** in any fetched SKILL.md, and
  `with_server.py` (the one downloaded script, read-only review) is a stdlib subprocess wrapper
  that only polls localhost ports.[4]
- **impeccable: launcher machinery excluded.** Its Setup step runs `scripts/impeccable context`,
  which "runs a self-contained binary that ships next to it or is downloaded once on first run".[14]
  That is a binary download + execution path — **do not run**. Its `hooks` command installs a design
  detector hook that "auto-runs the detector after UI file edits" and its `pin` command writes
  standalone command shortcuts into agent directories — environment mutations, also excluded.[14]
  The *checklist and scoring text* (audit, polish, layout, critique-rubric) is plain markdown with
  no such machinery and is safe to apply manually.
- **web-quality-skills: tool routing assumes Chrome DevTools MCP** (e.g. "with Chrome DevTools MCP,
  use `lighthouse_audit`")[7] — not available in Hermes. The fallbacks it names (Lighthouse CLI,
  axe, PageSpeed Insights) are installable but not currently installed. Its `scripts/analyze.sh`
  smoke-test script was not downloaded or executed.[11]
- **webapp-testing: requires Python Playwright**, not verified installed here; treat as optional.
  Its example uses `/tmp/` paths, which need Windows adjustment if ever adapted.[4]
- **SEO claims are measured**: "Syntax and eligibility signals, not guaranteed rich results".[10]
- anthropics/skills licenses its skills via per-skill `LICENSE.txt` files (Apache-2.0)[3][5], not a
  repo-root LICENSE.
- **vercel-labs/web-design-guidelines does not exist** — GitHub API returned 404 for both the repo
  and an org-wide name search (2026-11-17). Excluded from the set.

## 3. Application decision per skill

| Skill | Decision | Why / how it's applied |
|---|---|---|
| frontend-design | **ADOPT as doctrine** | Two-pass plan-then-build process; anti-default calibration list (e.g. it names the warm-cream/#F4F1EA + terracotta cluster as an AI tell)[2]; typography- and copy-as-design doctrine. Pure guidance, zero tools. |
| accessibility (wqs) | **ADOPT as acceptance gate** | WCAG 2.2 checklists + evidence-led audit workflow; explicitly warns a Lighthouse 100 is not conformance.[7] |
| web-quality-audit (wqs) | **ADOPT as pre-deploy gate** | Category checklist (perf/a11y/seo/best-practices) with measured-vs-hypothesized separation.[11] |
| seo + core-web-vitals (wqs) | **ADOPT for the public deployment** | GitHub Pages site is public; crawlability, structured data, LCP/INP/CLS thresholds apply.[9][10] |
| impeccable audit/polish/layout | **ADAPT — checklists only** | P0–P3 severity model, 5-dimension scoring, drift classification, polish triage order, squint test.[15][16][17] |
| impeccable critique-rubric | **ADAPT — optional** | 496-line heuristic scoring rubric; use sparingly as an audit checklist.[18] |
| impeccable launcher/hooks/pin | **REJECT** | Binary download, edit hooks, shortcut writes.[14] |
| webapp-testing | **SKIP for now** | browser_exec + dogfood already cover E2E smoke; revisit only if Playwright gets installed.[4] |

Recommended coherent set: **claude-design (installed, process driver) + popular-web-designs
(installed, visual vocab) + frontend-design doctrine + wqs accessibility/web-quality-audit/seo
checklists as gates + impeccable polish/audit checklists as the pre-deploy pass.[2][7][11] That is 3
installed skills + 4 applied references; everything else in the inventory stays archived.

## 4. What each adds beyond the installed skills

- **vs claude-design (installed):** claude-design gives surface archetypes (Monitor/Operate/…) and
  a 10-point slop diagnostic; frontend-design adds the *plan-review-before-build* pass and a
  calibration list of concrete current AI defaults (exact hexes, broadsheet layouts, eyebrow labels)
  that claude-design does not enumerate.[2] They compose: claude-design picks the surface, then
  frontend-design's review pass rejects the templated plan. No replacement, real additive coverage.
- **vs popular-web-designs (installed):** that skill supplies ready-made visual systems of real
  brands; nothing in the collected set supplies palettes — it instead supplies *negative* guidance
  (which defaults to avoid) and quality gates. Complementary, zero overlap.[2]
- **vs test-driven-development (installed):** TDD enforces unit-level RED-GREEN-REFACTOR. The
  collected material adds the *acceptance layer above it*: browser-level E2E patterns (webapp-testing[4])
  and post-build quality gates (a11y, CWV, SEO checklists[7][9][10]). Different test stage; no conflict.
- **vs dogfood / design-md (installed):** dogfood is exploratory QA without a checklist; wqs +
  provide the systematic checklist dogfood lacks. design-md already checks WCAG contrast
  for token specs; wqs accessibility extends that to full-page WCAG 2.2 coverage.[7][11]

## 5. Application tests (precise, runnable on the rebuild)

1. **T1 Contrast (gate: pass):** compute contrast of every text/control pair; assert ≥4.5:1 normal,
   ≥3:1 large/UI, per wqs thresholds.[7]
2. **T2 Keyboard (gate: pass):** tab through every page; assert visible focus ring, skip-to-content
   link, no traps, logical order — no mouse.[7]
3. **T3 CWV (gate: pass on deploy):** LCP <2.5s, CLS <0.1, INP <200ms on a mobile-throttled profile;
   measure with Lighthouse CLI or PageSpeed fallback (no Chrome DevTools MCP here).[9][11]
4. **T4 Semantics/SEO (gate: pass):** each page: one descriptive h1, ordered headings, `lang`
   attribute, unique title/meta description, robots.txt + sitemap.xml present, JSON-LD validates.[10]
5. **T5 Anti-slop (gate: design review):** run claude-design's slop diagnostic AND frontend-design's
   calibration list; assert no warm-cream/terracotta default, no 01/02/03 numbering unless the
   content is a sequence, no ALL-CAPS eyebrows.[2]
6. **T6 Pre-deploy audit (gate: score):** score the 5 impeccable audit dimensions (a11y, perf,
   theming, responsive, integrity), P0/P1 must be zero before deploy; then run the polish checklist
   items with rendered evidence, not bare "yes".[15][16]
7. **T7 Truthfulness:** every applied checklist item carries evidence (screenshot, axe/Lighthouse
   output, or source line); no claim of conformance from an aggregate score alone.[7]

## 6. Key recommendations

- Apply the **coherent set in §3**; treat `skill-sources/` as the archived reference so future
  passes don't re-fetch.[2][7]
- Re-verify impeccable's engine behavior *only from the repo* if anyone ever proposes running it;
  the checklists stand alone and need no engine.[14]
- If browser-level automated gates become a priority, installing Python Playwright (then adapting
  webapp-testing's decision tree with Windows-safe paths) is the cheapest upgrade — not a skill
  install, a test dependency.[4]
- Record provenance when the rebuild actually applies these: this ledger is the source map
  (`skill-sources/ledger.json`), re-run `sources.py verify` on any derived docs.

## Sources

[1] https://github.com/anthropics/skills — anthropics/skills (repo)
    > "Public repository for Agent Skills"
[2] https://raw.githubusercontent.com/anthropics/skills/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/frontend-design/SKILL.md — frontend-design SKILL.md
    > "a warm cream background (near #F4F1EA) with a high-contrast serif display and a terracotta or warm-clay accent (often near #D97757"
[3] https://raw.githubusercontent.com/anthropics/skills/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/frontend-design/LICENSE.txt — frontend-design LICENSE
    > "Version 2.0, January 2004"
    > "Apache License Version 2.0, January 2004"
[4] https://raw.githubusercontent.com/anthropics/skills/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/webapp-testing/SKILL.md — webapp-testing SKILL.md
    > "Always launch chromium in headless mode"
[5] https://raw.githubusercontent.com/anthropics/skills/e4bb5d960d87126ff3b3a8af1a104b7db67560ba/skills/webapp-testing/LICENSE.txt — webapp-testing LICENSE
    > "Apache License Version 2.0, January 2004"
[6] https://github.com/addyosmani/web-quality-skills — web-quality-skills (repo)
    > "Agent Skills for optimizing web quality based on Lighthouse and Core Web Vitals."
[7] https://raw.githubusercontent.com/addyosmani/web-quality-skills/afa8da942115f2961fdbfa80807ea0b232ff6c00/skills/accessibility/SKILL.md — wqs accessibility
    > "Automated tools detect only a subset of accessibility barriers: a score of 100 is not WCAG conformance, and a low score does not replace issue-level evidence."
    > "with Chrome DevTools MCP, use lighthouse_audit"
[8] https://raw.githubusercontent.com/addyosmani/web-quality-skills/afa8da942115f2961fdbfa80807ea0b232ff6c00/skills/performance/SKILL.md — wqs performance
    > "Starting performance budget"
[9] https://raw.githubusercontent.com/addyosmani/web-quality-skills/afa8da942115f2961fdbfa80807ea0b232ff6c00/skills/core-web-vitals/SKILL.md — wqs core-web-vitals
    > "Measure before optimizing"
[10] https://raw.githubusercontent.com/addyosmani/web-quality-skills/afa8da942115f2961fdbfa80807ea0b232ff6c00/skills/seo/SKILL.md — wqs seo
    > "Syntax and eligibility signals, not guaranteed rich results"
[11] https://raw.githubusercontent.com/addyosmani/web-quality-skills/afa8da942115f2961fdbfa80807ea0b232ff6c00/skills/web-quality-audit/SKILL.md — wqs web-quality-audit
    > "Comprehensive quality review that combines live browser evidence with source inspection."
[12] https://raw.githubusercontent.com/addyosmani/web-quality-skills/afa8da942115f2961fdbfa80807ea0b232ff6c00/LICENSE — wqs LICENSE
    > "MIT License Copyright"
[13] https://github.com/pbakaus/impeccable — pbakaus/impeccable (repo)
    > "The design vocabulary for your coding agent. Steer with polish and bolder, review with critique and audit, catch AI slop before it ships."
[14] https://raw.githubusercontent.com/pbakaus/impeccable/d41d9860b0094dcb68030657da63461212835aaa/.hermes/skills/impeccable/SKILL.md — impeccable SKILL.md (.hermes)
    > "The launcher runs a self-contained binary that ships next to it or is downloaded once on first run; no Node or other runtime is required."
    > "manages the design detector hook for this project (auto-runs the detector after UI file edits and surfaces findings)"
[15] https://raw.githubusercontent.com/pbakaus/impeccable/d41d9860b0094dcb68030657da63461212835aaa/.hermes/skills/impeccable/reference/audit.md — impeccable audit.md
    > "Touch targets: Interactive elements < 44x44px"
[16] https://raw.githubusercontent.com/pbakaus/impeccable/d41d9860b0094dcb68030657da63461212835aaa/.hermes/skills/impeccable/reference/polish.md — impeccable polish.md
    > "Polish is refinement, never concealed redesign."
[17] https://raw.githubusercontent.com/pbakaus/impeccable/d41d9860b0094dcb68030657da63461212835aaa/.hermes/skills/impeccable/reference/layout.md — impeccable layout.md
    > "Apply the squint test."
[18] https://raw.githubusercontent.com/pbakaus/impeccable/d41d9860b0094dcb68030657da63461212835aaa/.hermes/skills/impeccable/reference/critique-rubric.md — impeccable critique-rubric.md
    > "Cognitive load is the total mental effort required to use an interface."
[19] https://raw.githubusercontent.com/pbakaus/impeccable/d41d9860b0094dcb68030657da63461212835aaa/LICENSE — impeccable LICENSE
    > "Apache License Version 2.0, January 2004"
