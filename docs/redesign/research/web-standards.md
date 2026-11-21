# Web Standards for the Insight Gaps Redesign — Research & Acceptance Gates

Research deliverable for the redesign execution contract (`docs/redesign/ORDER.md`).
Scope: standards that the rebuilt static site must meet before local delivery is
accepted, and the engineering decision between the existing plain-HTML/Jinja
pipeline and an Astro rewrite. This document prescribes gates; it does not claim
any of them are already met by the current site.

Evidence convention: every external claim carries a bracketed citation id; the
Sources block at the end maps ids to URLs, with verbatim supporting quotes.
Facts about the current repository were measured directly in this checkout and
carry no citation.

---

## 1. Current-state baseline (measured in this checkout)

- The site is plain static HTML/CSS/JS deployed from the repository root (no
  build step on the host; `scripts/sync_root.py` mirrors `public/` into the
  root for the current Cloudflare configuration).
- `scripts/build.py` declares that it reads `content/**`, `config/*.toml`,
  `site.json`, `templates/**` and `corrections.log.jsonl` and writes `public/`.
  **Neither `content/` nor `config/` exists in the checkout** — the legacy
  build cannot run as documented. This is the known blocker recorded in
  `ORDER.md` ("Legacy build references missing content/ and config/").
- `scripts/validate.py` is a fail-closed validation gate (metadata, links,
  assets, route set, sitemap, corrections schema, leak scan) and is the only
  part of the pipeline that validates output produced by other means.
- Search is Pagefind: a `pagefind/` bundle is committed at root and a
  `/search/` page exists.
- Root pages already carry viewport meta, canonical, Open Graph/Twitter meta,
  JSON-LD `WebSite`, a skip link, and `robots.txt` with a `Sitemap:` directive.
- `robots.txt` uses `Content-Signal:`, a crawler-behavior proposal that is not
  part of the robots exclusion protocol [unverified] — treat it as advisory,
  never as a guarantee any crawler honors.
- Templates reference `assets/css/components.css` and Google Fonts
  preconnects; the deployed `assets/css/` contains only `style.css` (≈43 KB)
  and `assets/js/scrollytelling.js` (≈28 KB). Fonts directory exists under
  `assets/fonts/`.

## 2. Architecture decision: static plain HTML + Jinja vs Astro

Recommendation: **keep the static plain-HTML + Jinja pipeline. Do not adopt
Astro.** Repair the existing build's missing inputs instead of migrating.

- The site's requirements are content pages, not application state. Astro's
  own positioning is "the web framework for building content-driven websites
  like blogs, marketing, and e-commerce" and its headline cost saving is
  "Zero JS, by default: Less client-side JavaScript to slow your site
  down."[13] A hand-built static site with the current minimal JS already
  achieves zero-framework JS; adopting Astro would trade that for a new
  toolchain, node dependency graph, and a rewrite of every route — risk with
  no requirement it satisfies.
- `ORDER.md` already decides this: "Prefer the simplest reproducible static
  architecture compatible with existing GitHub Pages hosting over adding a
  framework for appearance alone."
- The measurable win Astro advertises is removal of client-side JS cost[13];
  the redesign should instead enforce the budget gates in §4.2 on the existing
  stack, which is where the actual JS lives (`scrollytelling.js`).[13]
- Pagefind is generator-agnostic: it "runs after your static generator, and
  outputs a static search bundle to your generated site."[12] Keeping Jinja
  (or plain HTML) costs nothing in search capability.[12]
- Rejected ideas: Astro migration (fashionable rewrite, violates the
  simplicity decision, requires node toolchain); any client-rendered SPA
  pattern (contradicts progressive enhancement baseline[6] and the no-JS
  gate §4.3); a CMS (hosting constraint, no requirement).

### 2.1 Simplest compatible repair of the build

Two candidate repairs; both preserve routes, deployment, and the validate gate:

- **Option A (recommended): make the repository root the source of truth.**
  Keep `validate.py` as the deploy gate running against the root site; stop
  treating `build.py` as the producer of truth. Retire or repurpose `build.py`
  as an optional template renderer that no longer claims `content/`/`config/`
  inputs; document in its docstring that the root is canonical. `sync_root.py`
  becomes a no-op until the Cloudflare dashboard build setting is fixed.
  Cost: one doc change + removing dead input claims; no content migration.
- **Option B: reconstruct `content/` and `config/*.toml`** from the existing
  root HTML and `site.json`, then run `build.py` → `public/` → `sync_root.py`
  as originally designed. Cost: a one-time migration of every page's data,
  then permanent dual-source risk (root and `content/` drift).
- Either way: **never** let two processes write one output directory
  (single-writer rule in `ORDER.md`), and keep `validate.py` fail-closed.

## 3. Standards gates

### 3.1 Accessibility — WCAG 2.2 Level AA (minimum bar)

Primary source: W3C Recommendation WCAG 2.2[1]; ARIA usage governed by the
WAI-ARIA Authoring Practices Guide[2].

1. **Reflow (SC 1.4.10, AA).** Content must be "presented without loss of
   information or functionality, and without requiring scrolling in two
   dimensions" — vertical scrolling must work at a width equivalent to 320 CSS
   pixels.[1] Gate: every page usable (no horizontal scroll, no clipped
   content) at 320 px viewport width; data tables get responsive treatment.
2. **Resize text (SC 1.4.4, AA).** Text must be resizable "up to 200 percent
   without loss of content or functionality."[1] Gate: 200 % browser zoom (and
   400 % where feasible) breaks no layout, overlaps no controls.
3. **Target size (SC 2.5.8, AA, new in 2.2).** Pointer targets are "at least
   24 by 24" CSS pixels (with a spacing exception).[1] Gate: nav links, share
   buttons, footnote links, pagefind UI hits 24×24 effective hit area on
   touch.
4. **Focus not obscured (SC 2.4.11, AA, new in 2.2).** A component that
   "receives keyboard focus" must not be "entirely hidden due to
   author-created content" (sticky headers, toasts).[1] Gate: full keyboard
   pass with visible focus ring on every interactive element, unobscured.
5. **Keyboard + ARIA.** Interactive patterns must follow APG patterns; the
   guide "describes how to apply accessibility semantics to common design
   patterns and widgets."[2] The governing principle: **"No ARIA is better
   than Bad ARIA"** — incorrect ARIA "controls the rendering of [the screen
   reader user's] non-visual experience."[16] Gate: only use ARIA roles the
   APG documents for a pattern that exists in the site; menu/accordion/tabs
   must have a complete keyboard interaction model, not just styling.
6. **Semantics before ARIA.** Prefer native elements (nav, main, headings,
   button) over ARIA re-implementations; the APG is for widgets, not for
   replacing HTML.[2][16]

### 3.2 Performance — lab vs field, budgets

1. **Lab vs field distinction.** "While all of the Core Web Vitals are, first
   and foremost, field metrics, many of them are also measurable in the
   lab."[3] Gate: record BOTH — lab (Lighthouse/local run per build) for
   regression checks during development, and CrUX field data for the deployed
   site as the release criterion. Lab scores may not be used to overrule field
   numbers.[3]
2. **LCP gate.** "sites should strive to have Largest Contentful Paint of 2.5
   seconds or less," measured at the 75th percentile, segmented mobile vs
   desktop.[4] Gate: p75 LCP ≤ 2.5 s on the deployed site's field data; lab
   LCP on a throttled mobile profile (Slow 4G) as the pre-deploy check.
3. **INP gate.** "An INP below or at 200 milliseconds means a page has good
   responsiveness" (500 ms = poor).[15] Gate: p75 INP ≤ 200 ms for article
   pages; interaction handlers audited for long tasks (the scrollytelling
   script is the current risk area).
4. **Asset budget (realistic for Bangladesh).** web.dev's default starting
   numbers: under 5 s Time to Interactive and "Under 170 KB of critical-path
   resources (compressed/minified)."[5] For a Dhaka audience on 2G/3G and
   metered data, tighten this: **critical-path (compressed) ≤ 170 KB per page;
   total page weight ≤ 400 KB; JS ≤ 30 KB compressed; CSS ≤ 20 KB compressed;
   zero render-blocking third-party scripts.** These tighter numbers are an
   editorial engineering choice derived from the 170 KB figure[5], not a
   quoted standard; the 170 KB / 5 s floor is the sourced requirement.
5. **Field reality for mobile.** CWV thresholds are the same for mobile and
   desktop, but the 75th-percentile field measurement must be segmented
   "across mobile and desktop devices."[4][15] Gate: before launch, collect
   field data on at least one typical Bangladesh mobile network; if CrUX has
   insufficient volume for the origin, run a manual RUM sample and record it.

### 3.3 Progressive enhancement and no-JS

1. **Baseline content without JS.** Progressive enhancement "provides a
   baseline of essential content and functionality to as many users as
   possible, while delivering the best possible experience only to users of
   the most modern browsers that can run all the required code."[6] Gate:
   every editorial page must convey its full text, images, data tables,
   corrections notice, and metadata with JavaScript disabled; JS may only
   enhance (scrollytelling framing, search UI, theme toggle), never gate
   content.[6]
2. **Reduced motion.** `prefers-reduced-motion` "detect[s] if a user has
   enabled a setting on their device to minimize the amount of non-essential
   motion."[7] Gate: any scroll-driven animation, parallax, or auto-play
   motion is disabled or reduced to essential state changes when the media
   feature is set; scrollytelling must degrade to a static, readable
   layout.[7]
3. **Responsive images.** Art direction and resolution switching must use
   `srcset`/`sizes`/`<picture>` (the "resolution switching problem"[8]) rather
   than serving desktop-weight images to phones. Gate: no investigation page
   ships an image larger than 2× its rendered CSS width at any breakpoint;
   `loading="lazy"` on below-fold images; explicit `width`/`height` or
   aspect-ratio CSS on all content images to prevent CLS (a Core Web Vital,
   alongside LCP and INP).[3][8]
4. **Print.** "You can use the CSS `@media` at-rule to set different styles
   for your webpage when it is printed on paper or as a PDF versus when it is
   displayed on the screen."[9] Gate: `@media print` stylesheet that hides
   nav/footer/UI, expands the content column, prints full URLs for links, and
   renders data tables legibly — investigations are read as paper evidence by
   stakeholders.

### 3.4 Search, SEO, and semantics

1. **NewsArticle structured data.** "Adding `Article` structured data to your
   news, blog, and sports article pages can help Google understand more about
   the web page and show better title text, images, and date information
   for the article in search results on Google Search and other properties
   (for example, Google News and the Google Assistant)."[10] Gate: every
   investigation page carries JSON-LD `NewsArticle` with `headline`,
   `image` (1:1, 4:3, 16:9 where available), `datePublished`, `dateModified`
   (updated on every correction — ties to the corrections log), and `author`;
   `dateModified` must change when a correction is published.[10]
2. **No markup requirement for News.** Google's Top stories eligibility does
   not require markup; markup is an explicit signal, not a ranking
   entitlement.[10] Do not promise ranking outcomes in editorial or technical
   docs.
3. **Crawl/index fundamentals.** "Google is a fully automated search engine
   that uses programs called crawlers to explore the web constantly, looking
   for pages to add to our index."[11] Gates: valid `sitemap.xml` matching the
   canonical route set (already enforced by `validate.py`); `robots.txt`
   allows the search crawlers (current file does) while blocking
   `/in-progress/`; every public page has a unique, self-referential
   canonical; investigation pages keep their existing URLs — no redirects,
   no route deletion (contract requirement).
4. **Site search (Pagefind).** Pagefind "outputs a static search bundle to
   your generated site" and indexes after build — "you don't need to build a
   search index by hand."[12] Gates: reindex after every rebuild (bundle
   regenerated, not hand-edited)[12]; search results page works with the same
   no-JS fallback principle — with JS disabled the search form degrades
   gracefully to browse navigation rather than breaking[6]; search must cover
   investigations and analyses (respecting the tracks' separation in
   navigation, not in indexing).
5. **Semantics.** Heading hierarchy (one `h1`, no skipped levels), `time`
   with `datetime` for publication/correction dates, `lang` on the document
   (Bengali segments get `lang="bn"`), figure/figcaption for chart images,
   and semantic `table` with `scope` attributes for data tables.

### 3.5 Contact and source-safety — no false promises

Governing source: EFF Surveillance Self-Defense threat modeling.[14]

- The contact page must not claim encryption or anonymity it does not
  provide. A mailto link, a hosted form, or a Signal handle is **not**
  end-to-end encrypted between the source and the newsroom unless the tool
  itself provides E2EE — and even then metadata exists. "Trying to protect
  all your data from everything all the time is impractical and
  exhausting"; security begins with "determining what you need to protect
  and from whom you need to protect it" — threat modeling.[14]
- Gate: the contact page states plainly (a) what channel is offered, (b) its
  actual confidentiality properties, and (c) a pointer to a threat-modeling
  guide for sources (link to EFF SSD, no registration); it never contains
  wording like "fully encrypted", "anonymous", or "untraceable".
- Gate: a tip through any channel is acknowledged only as received; the UI
  must never show a fabricated "submission succeeded" state (contract rule
  against fake submission success applies to the redesign too).

## 4. Acceptance gate summary (what QA must record)

A redesign is acceptable only with recorded, dated evidence for each item:

| # | Gate | Source |
|---|---|---|
| A1 | 320 px reflow, no 2-D scroll | [1] |
| A2 | 200 % zoom, no loss/clipping | [1] |
| A3 | ≥ 24×24 px touch targets | [1] |
| A4 | Full keyboard pass, visible unobscured focus | [1][2] |
| A5 | ARIA only per APG; "no ARIA > bad ARIA" | [2][16] |
| P1 | Lab + field CWV recorded; field is release gate | [3] |
| P2 | p75 LCP ≤ 2.5 s | [4] |
| P3 | p75 INP ≤ 200 ms | [15] |
| P4 | Critical path ≤ 170 KB compressed; total ≤ 400 KB | [5] |
| E1 | All content readable with JS disabled | [6] |
| E2 | Reduced-motion fallback for scrollytelling | [7] |
| E3 | srcset/sizes/picture; images ≤ 2× rendered size | [8] |
| E4 | @media print stylesheet present | [9] |
| S1 | NewsArticle JSON-LD incl. dateModified on correction | [10] |
| S2 | Sitemap == canonical route set; robots intact | [11] |
| S3 | Pagefind reindexed per build; graceful no-JS search | [12] |
| T1 | Contact page: honest capability wording, no false encryption/anonymity | [14] |
| B1 | Build repair chosen (Option A or B) and documented; validate.py passes | §2.1 |

## 5. Open gaps

- Field (CrUX) data for insightgaps.com may be thin; RUM sample needed
  (§3.2.5) before launch claims.
- `Content-Signal` in robots.txt is non-standard [unverified] — decide
  whether to keep, with the understanding it is advisory.
- The current `assets/js/scrollytelling.js` (~28 KB) is the main risk to
  P3/P4; audit it against the reduced-motion and budget gates before reuse.
- No source was found in this pass for a machine-checkable "Bangladesh
  bandwidth" figure; budgets in §3.2.4 are derived from web.dev's 170 KB
  floor[5], which the report treats as the authoritative number.

## Sources

[1] https://www.w3.org/TR/WCAG22 — WCAG 2.2 (W3C Recommendation)
    > "Content can be presented without loss of information or functionality, and without requiring scrolling in two dimensions"
    > "receives keyboard focus, the component is not entirely hidden due to author-created content."
    > "up to 200 percent without loss of content or functionality."
    > "is at least 24 by 24"
[2] https://www.w3.org/WAI/ARIA/apg — WAI-ARIA Authoring Practices Guide (APG)
    > "This guide describes how to apply accessibility semantics to common design patterns and widgets."
[3] https://web.dev/vitals — Web Vitals (web.dev)
    > "While all of the Core Web Vitals are, first and foremost, field metrics, many of them are also measurable in the lab."
[4] https://web.dev/articles/lcp — Largest Contentful Paint (LCP) - web.dev
    > "To provide a good user experience, sites should strive to have Largest Contentful Paint of 2.5 seconds or less."
[5] https://web.dev/articles/performance-budgets-101 — Performance budgets 101 - web.dev
    > "Under 170 KB of critical-path resources (compressed/minified)"
[6] https://developer.mozilla.org/en-US/docs/Glossary/Progressive_enhancement — Progressive enhancement - MDN
    > "Progressive enhancement is a design philosophy that provides a baseline of essential content and functionality to as many users as possible, while delivering the best possible experience only to users of the most modern browsers that can run all the required code."
[7] https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion — prefers-reduced-motion - MDN
    > "The prefers-reduced-motion CSS media feature is used to detect if a user has enabled a setting on their device to minimize the amount of non-essential motion."
[8] https://developer.mozilla.org/en-US/docs/Web/HTML/Responsive_images — Responsive images - MDN
    > "This is called the resolution switching problem."
[9] https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_media_queries/Printing — Printing (CSS media queries) - MDN
    > "You can use the CSS @media at-rule to set different styles for your webpage when it is printed on paper or as a PDF versus when it is displayed on the screen."
[10] https://developers.google.com/search/docs/appearance/structured-data/article — Article/NewsArticle structured data - Google Search Central
    > "Adding Article structured data to your news, blog, and sports article pages can help Google understand more about the web page and show better title text, images, and date information for the article in search results on Google Search and other properties (for example, Google News and the Google Assistant)."
    > "While there's no markup requirement to be eligible for Google News features like Top stories, you can add Article to more explicitly tell Google what your content is about"
[11] https://developers.google.com/search/docs/fundamentals/seo-starter-guide — SEO Starter Guide - Google Search Central
    > "Google is a fully automated search engine that uses programs called crawlers to explore the web constantly, looking for pages to add to our index."
[12] https://pagefind.app/docs — Pagefind documentation
    > "Pagefind runs after your static generator, and outputs a static search bundle to your generated site."
    > "With Pagefind, you don't need to build a search index by hand — the index is generated for you from your generated site."
[13] https://docs.astro.build/en/concepts/why-astro — Why Astro - Astro docs
    > "Zero JS, by default: Less client-side JavaScript to slow your site down."
    > "Astro is the web framework for building content-driven websites like blogs, marketing, and e-commerce."
[14] https://ssd.eff.org/module/your-security-plan — Your Security Plan - EFF Surveillance Self-Defense
    > "Trying to protect all your data from everything all the time is impractical and exhausting."
    > "You can counter the threats you face by determining what you need to protect and from whom you need to protect it. This is the process of security planning, often referred to as “ threat modeling .”"
[15] https://web.dev/articles/inp — INP
    > "An INP below or at 200 milliseconds means a page has good responsiveness."
[16] https://www.w3.org/WAI/ARIA/apg/practices/read-me-first — APG Read Me First
    > "No ARIA is better than Bad ARIA"
    > "For screen reader users, ARIA controls the rendering of their non-visual experience."
