# Editorial Benchmarks — Investigative Journalism Website Design Research

Prepared for the Insight Gaps Bureau redesign. Research subagent deliverable.
Companion source data: `research/editorial-sources/` (raw page captures, ledger, browser probes, screenshots).

---

## 1. Purpose, scope and method

This report extracts the website *structures* of eight reference organizations and
translates them into implementable decisions for the Insight Gaps rebuild. It is a
benchmark of observed structure, not a performance audit.

**Organizations studied (8, all live-fetched Nov 2026):** ProPublica, Reuters
Graphics, The Markup, Bellingcat, ICIJ, The Pudding, Lighthouse Reports, Rest of
World.

**Method.** Pages were fetched as full documents, not search snippets. Two
extraction routes were used:

1. `web_extract` (full-page text; head+tail with full text on disk for long pages).
2. A real browser session (`browser_exec`) for JS-rendered pages (ProPublica article
   body, The Markup article body, ProPublica corrections list, Reuters Graphics index,
   The Pudding, Rest of World, Lighthouse home), plus three programmatic probes saved
   under `editorial-sources/`:
   - `visual_tokens.json` — computed CSS colors/fonts for all seven homepages
     (visual identity evidence without a vision model).
   - `search_probe.json` — presence of search inputs, search forms, RSS feeds per site.
   - `mobile_checks.json` — emulated narrow-viewport checks (horizontal overflow,
     hamburger controls, font sizes) on four article/home pages.
   - `screenshots/` — seven homepage captures (vision-model analysis succeeded for
     ProPublica only; the upstream vision service was rate-limited for the rest, so
     visual-identity claims for the other orgs rest on computed styles, DOM text and
     image alt-text, not on screenshot reading).

**Deliberately NOT measured (state this plainly in any downstream plan):** page
load speed, Lighthouse/performance scores, WCAG audit results, server response
times, analytics, and audience behavior. Any "performance" framing in this report
is explicitly marked as unmeasured. Also note: ProPublica's screenshot rendered in
dark mode because the headless browser reports a dark color-scheme preference and
ProPublica honors it via an explicit "Change Appearance — Auto/Light/Dark" control
on articles[16]; no claim is made about which mode is its default.

---

## 2. Coverage table

| # | Org | Pages captured | Files |
|---|---|---|---|
| 1 | ProPublica | home, article, corrections, tips | 4 + browser captures |
| 2 | Reuters Graphics | graphics index, one graphics story | 2 |
| 3 | The Markup | home, ethics, article | 3 |
| 4 | Bellingcat | home, guides index, guide article, contact, funding | 5 |
| 5 | ICIJ | home, investigations archive, article, leak page | 4 |
| 6 | The Pudding | home, one visual essay | 2 + browser capture |
| 7 | Lighthouse Reports | home, methodology archive, methodology explainer, investigation, got-a-story | 5 |
| 8 | Rest of World | home | 1 + browser capture |

Total: **29 unique URLs registered in the citation ledger** (26 cited in this
report; 3 registered but uncited — all three are 404 pages: two were replaced
by their correct equivalents in the cited set, one left unfetched as an
optional follow-up. The 404s themselves are evidence that reference sites also
break URLs).

---

## 3. Information architecture — what the field actually ships

### 3.1 Homepage sectioning

- **ProPublica** leads with latest investigations, then persistent series hubs
  ("Life of the Mother", "The Dominican Baseball Factory"), a "Browse Topics"
  taxonomy, and institutional links (About Us, Impact, Staff, Partners, Contact,
  Press, Send Us Tips) with a mission sentence: "ProPublica is a nonprofit,
  investigative newsroom that exposes corruption… including nine Pulitzer
  Prizes."[1]
- **The Markup** home is organized by *editorial function*: This Just In →
  Investigations → Impact → Blueprints → Tools → Inside The Markup. The
  Blueprints section carries the trust payload: "We publish our datasets,
  methodologies, story recipes, and processes so communities, journalists, and
  researchers can check our work and build on our reporting."[2]
- **Lighthouse Reports** top nav is organized by *investigative system* (Borders,
  Food Systems, Migration, Surveillance, War Winners) with a secondary
  accountability cluster: Impact Highlights, Methodologies, Backlight, Prizes &
  Nominations, Annual Reports, Partner Survey, plus "Got a Story?" and Donate[29].
- **ICIJ** home is organized by *project brands* (China Capital, Cancer Calculus,
  Damascus Dossier, Panama Papers…) above a chronological stream[3]; its
  Investigations archive groups the same projects with years and per-story
  bylines[9].
- **Rest of World** navigates by *region* (Africa, Asia, China, Latin America,
  South Asia…) *and* topic (Access & Connectivity, E-commerce, Labor, Money,
  Politics…), plus curated collections ("The AI Race", "The India Story") and
  per-story reading-time estimates ("7 MIN READ")[14].

**Readings for Insight Gaps.** The dominant IA pattern is: story stream +
series/project hubs + an institutional/trust cluster. A small bureau does not
need all three at full weight. The Markup/Lighthouse move — making *methodology
and impact* first-class homepage sections, not footer links — is the most
transferable idea, because it converts the organization's scarcest asset
(credibility) into navigation.

### 3.2 Series / project hubs

- ICIJ treats an investigation as a *hub*: a landing page per project that
  accumulates all stories, then individual stories carry the project tag[3][9].
- ProPublica series hubs carry a thematic subtitle ("How Abortion Bans Lead to
  Preventable Deaths")[1].
- Lighthouse ties every investigation to a *system* category in the nav[29].

**Pattern to adopt:** investigation → hub page → tagged stories → hub-linked
methodology. Insight Gaps investigations should be hub objects, not orphan
articles.

---

## 4. Article reading experience

Observed structural features on reference article pages:

| Feature | Where observed |
|---|---|
| **"Reporting Highlights" box** — 3 bullets written by reporters/editors, above the lede: "These highlights were written by the reporters and editors who worked on this story." | ProPublica article[16] |
| **Listen/audio version with duration** ("Listen 20:53") | ProPublica[16] |
| **Theme toggle** ("Change Appearance — Auto/Light/Dark") | ProPublica[16] |
| **In-article methodology section** ("How We Analyzed Data on Ectopic Pregnancies") | ProPublica[16] |
| **Contributors block + "Republish This Story for Free"** (CC licensing) | ProPublica[16] |
| **"This article is coreported with…" + "See our data here → GitHub"** (open data link in the article body) | The Markup[17] |
| **Credits block (Illustration / Editing) + Related stories + series branding** | The Markup[17] |
| **"Do you have a story about corruption, fraud, or abuse of power?" prompt** interleaved in article flow | ICIJ[18] |
| **"Support Bellingcat" + "Related articles" inline blocks** | Bellingcat guide[19] |
| **"Co-published with", dated, kicker-style subtitle** | Lighthouse investigation page[22] |

**Readings.** The field has converged on three article-page layers the current
Insight Gaps site almost certainly lacks: (1) an *at-a-glance* layer (Reporting
Highlights), (2) a *method* layer (in-article methodology + data link), (3) a
*provenance* layer (contributors, co-publication, credits, correction anchor).
None of these require JS. Adopt all three as plain-HTML components.

---

## 5. Evidence, methodology and corrections — the trust architecture

This is the strongest convergence across all eight orgs, and it is the section
the Insight Gaps redesign should lead with.

### 5.1 Corrections

- ProPublica maintains a **public corrections index** (`/corrections`, paginated)
  where each entry is a story heading followed by a dated correction statement,
  e.g. "Correction, Nov. 6, 2026: This story originally misidentified the
  university where David Martínez teaches…"[11].
- The Markup's ethics policy states: "When we learn that we have made a mistake,
  we will quickly seek to correct it in the place that the incorrect material
  originally appeared. We will make it easy for readers to contact us to seek
  corrections," and commits to transparency about updates "even if those changes
  occur just a few minutes or hours after publication."[7]

**Adopt:** a machine-visible corrections index (one correction per story entry,
dated, linked back to the story) plus an in-article correction/update anchor.
This is cheap on a static site: a `corrections/` page and a convention for
on-story update notices.

### 5.2 Methodology as content

- Lighthouse publishes a **Methodologies archive** — one "How we…" post per
  investigation ("How we measured the impact of movement restrictions in the
  West Bank", "How we analysed AI used to guess asylum seekers' ages")[10]. The
  West Bank explainer is a full technical document with sections for each method
  and an explicit **"Limitations and assumptions"** section at the end[21].
  Their investigation landing page has a fixed structure: METHODS → KEY FINDINGS
  → STORYLINES → CO-PUBLICATIONS[22].
- The Markup's **Blueprints** section publishes "datasets, methodologies, story
  recipes, and processes"[2]; its articles link the actual data on GitHub[17].
- ProPublica embeds "How We Analyzed…" inside the article[16].

**Adopt:** a `methodology/` archive (one page per investigation, limitations
section mandatory) linked both from the article and from a hub page. A
"limitations" section is the single highest-trust, lowest-cost pattern observed.

### 5.3 Ethics and funding transparency

- The Markup's ethics page opens with the Philip Meyer quote, "A journalism based
  on scientific method leaves a trail where error can be detected and truth
  verified," then covers accuracy/corrections, impartiality (donors never see
  stories pre-publication, no paying for interviews), and data ethics ("We don't
  cherry-pick from the data we have or exaggerate the strength of our findings
  where they are weak or uncertain.")[7].
- Bellingcat's funding page states its principles outright: no government
  funding, a donor-research policy for gifts ≥ €5,000, and links the full
  fundraising policy PDF[28].

**Adopt:** a public ethics + funding page for Insight Gaps. For a bureau in
Bangladesh this is risk-relevant (donor influence, defamation exposure), not
cosmetic.

---

## 6. Search and filtering

Observed via DOM probe (`search_probe.json`) and page captures:

- ProPublica exposes search with placeholder "Search articles, topics, projects
  or reporters" plus RSS[1].
- The Markup, ICIJ, Rest of World each expose a site search input[2][3][14];
  The Pudding uses a lightweight "Find a story..." input[13].
- **Bellingcat's guides index implements the only true faceted filter observed:
  Categories + Tags with an explicit "Open filter"/"Close filter" control**, and
  each guide lists its tags (e.g. "Copernicus, Environment, Fire")[12].
- The Pudding home filters its archive with tabs: All / Our Faves / Popular /
  Updating / Your Input / Video / Audio[13].
- Reuters Graphics index is a category-tagged card grid with "Load More
  Articles" (infinite scroll)[5].
- Lighthouse's homepage exposes **no visible search input** in the probe —
  an observed absence; navigation relies on its system categories[29].

**Adopt:** Bellingcat-style tag filtering on a static archive (tags as data
attributes + tiny JS or pure-CSS filter). **Reject:** infinite scroll as the
only archive mechanism (Reuters) — hostile to deep links, bookmarks and
low-bandwidth use; the Pudding/ProPublica model of a full searchable archive
with filters is safer for a static site.

---

## 7. Source safety

All major orgs maintain a dedicated, plain-language tips/leak page. The shared
template:

1. **What we want / what makes a good tip** (ProPublica: "Information that isn't
   already known… Specifics and receipts."[20]).
2. **Risk education** (ProPublica warns about work computers/networks; ICIJ
   warns that PGP encrypts only message contents, not the subject line or
   headers[20][26]).
3. **A ladder of channels, each with trade-offs**:
   - ProPublica: encrypted web form → Signal number → postal mail → SecureDrop
     with Tor instructions and codename semantics[20].
   - ICIJ: PGP key with fingerprint, Signal, WhatsApp, Wire, Telegram, Keybase,
     postal mail; a separate first-timer SecureDrop walkthrough exists on their
     site[26].
   - Lighthouse: Signal, ProtonMail address with PGP key ID and fingerprint,
     physical mail ("Coming soon: SecureDrop")[23].
4. **Impersonation defense**: ProPublica tells sources how to verify a reporter
   (staff bio pages list Signal handles; real reporters always carry an
   @propublica.org address)[20].
5. **Expectation-setting**: "We review every single tip… You may hear from us
   days, weeks, months or even years after you initially reached out."[20]

**Adopt for Insight Gaps:** a `/tips` page with the same four layers, honest
about what the bureau can and cannot protect (a small bureau should not promise
SecureDrop it cannot operate — Lighthouse's "coming soon" honesty is the model).
A visible PGP key + Signal contact + postal route + "verify a reporter" block is
achievable immediately.

---

## 8. Data storytelling

- **Reuters Graphics** ships bespoke scrollytelling pages per story; even an
  annual report is structured as sections with data callouts ("Our data", "A
  reminder of our goals")[25]. Its index treats every graphic as a first-class
  story with category tags[5].
- **The Pudding** essays are chaptered, numbered, animated narratives with a
  "Contents" list, a **"Pause animation"** control, a "BOSS BUTTON" (one-click
  escape to a benign screen), a "FRIEND BUTTON" (converts the page into a
  friend-safe view), and a closing **References** list citing sources like
  Wikipedia, JSTOR and author PDFs[27].
- **Lighthouse** quantifies and publishes its methods (2.6 billion GPS pings,
  60,000 Telegram messages) as part of the story's evidence[21].
- **Bellingcat** guides are step-by-step tool walkthroughs with screenshots and
  related-reading links — the "how we'd verify" genre; their public submission
  guidelines extend the same standard to outsiders: "We strive to have as much
  transparency as possible with the digital evidence we use in our
  investigations, and require the same in our article submissions."[19][24]

**Readings.** The Pudding's boss/friend buttons and pause control are *harm
reduction for readers*, cheap on any site (a link to a neutral page; `prefers-
reduced-motion` CSS) and directly relevant to a bureau whose subjects include
sensitive Bangladesh investigations. **Adopt:** chaptered long-forms, inline
references list, static SVG charts (no chart library needed at Insight Gaps'
scale), pause/reduced-motion support. **Reject:** full Pudding-style animation
stacks — they demand heavy JS and high device capability, unverified for a
low-bandwidth audience; treat animated scrollytelling as an optional enhancement
layer, never as the only way to read the story.

---

## 9. Mobile access (observed, narrow)

From `mobile_checks.json` (emulated small viewport on 4 pages):

- **No horizontal overflow** detected on ProPublica article, The Markup article,
  The Pudding home or Rest of World home at the emulated viewport (scrollWidth
  ≤ innerWidth in all four cases).
- Each tested page exposes hamburger/menu controls and keeps body text at
  16px with article paragraphs at 17.5–24px.
- All tested pages declare a `width=device-width` viewport meta tag.

**Unmeasured (do not claim):** real-device rendering, tap-target sizing, page
weight, and load times. These belong in the implementation QA phase as *new*
tests (see §14), not as borrowed claims.

**Adopt:** the observed floor — 16px body, ≥17.5px article text, no horizontal
scroll, hamburger nav on narrow screens, viewport meta. Also note ProPublica's
audio version[16] and Rest of World's reading-time labels[14] as mobile-friendly
reading aids that cost almost nothing on a static site.

---

## 10. Visual identity (observed tokens)

Computed-style probe (`visual_tokens.json`), plus one vision-model screenshot
reading (ProPublica) and DOM/alt-text evidence:

| Org | Body/typography | Colors observed | Character |
|---|---|---|---|
| ProPublica | Sans "Brut Grotesque" body; serif "Feature Headline" for headlines; dark mode honored via explicit theme control | black/white + red-orange donate accent (screenshot reading) | institutional gravitas, newspaper heritage[1][16] |
| The Markup | Sans "messina" body; serif "ivar-display" headlines | navy `rgb(36,42,73)` dominant; homepage artwork described in its own alt-text as "pink and navy duotone" | calm, precise, data-lab[2][17] |
| ICIJ | "Poppins" for body and headings | white background, black text | clean, neutral, let-the-stories-speak[3] |
| Bellingcat | "Atlas Grotesk" throughout | white body, near-black `rgb(26,25,24)` header, black links | utility/field-manual[4] |
| The Pudding | "Gooper SemiCondensed" serif display; "Atlas Grotesk" UI | dark `rgb(25,25,25)` background, light `rgb(239,239,239)` text | playful, opinionated[13] |
| Rest of World | "Moderat" sans | white, black links | editorial magazine, restrained[14] |
| Lighthouse | "Burgess" serif body; "Poppins" headings | white; violet accent `rgb(153,0,255)` on buttons | academic-journal meets campaign site[29] |

**Reading for Insight Gaps.** Two distinct families exist: *institutional*
(ProPublica/ICIJ/RoW: near-monochrome, serif authority) and *expressive*
(Pudding dark theme, Lighthouse violet, Markup navy+pink). Nothing in the field
uses decorative theming on top of investigative content without a matching
brand system. The recommendation in §12 favors the institutional family with a
single distinctive accent, because Insight Gaps' brand must convey *trust in a
high-risk context*, and every accent color observed at the expressive end
(violet, pink, dark-mode-everything) is tightly coupled to that org's own
identity — copying one would read as copying, not as original design.

---

## 11. Concrete patterns: adopt vs reject

### Adopt (with source)

| # | Pattern | Model | Source |
|---|---|---|---|
| A1 | Series/project hub pages that aggregate stories | ICIJ, ProPublica | [3][9][1] |
| A2 | "Reporting Highlights" box above the lede, written by the reporters | ProPublica | [16] |
| A3 | In-article methodology section + standalone methodology archive with mandatory limitations section | ProPublica, Lighthouse, The Markup | [16][21][2] |
| A4 | Public corrections index, one dated entry per story, linked from the article | ProPublica | [11] |
| A5 | "See our data here" link to public datasets (GitHub) | The Markup | [17] |
| A6 | Ethics + funding-transparency page with concrete prohibitions | The Markup, Bellingcat | [7][28] |
| A7 | Tips page: what-makes-a-good-tip → risk education → channel ladder → verify-a-reporter | ProPublica, ICIJ, Lighthouse | [20][26][23] |
| A8 | Tag filtering on archives (categories + tags, explicit open/close) | Bellingcat | [12] |
| A9 | Full archive with filters + RSS feed | ProPublica, The Pudding | [1][13] |
| A10 | Reading-time labels and audio versions | Rest of World, ProPublica | [14][16] |
| A11 | Chaptered long-forms with contents list, inline references, pause/reduced-motion | The Pudding | [27] |
| A12 | Article credits block (authors, illustration, editing, co-publication) | The Markup, Lighthouse | [17][22] |
| A13 | Republish/CC licensing statement | ProPublica | [16] |
| A14 | Theme toggle (Auto/Light/Dark) as an article control | ProPublica | [16] |
| A15 | Fixed structural template for investigations (Methods → Key Findings → Storylines → Co-publications) | Lighthouse | [22] |

### Reject (with reason)

| # | Pattern | Reason |
|---|---|---|
| R1 | JS-lazy article bodies (ProPublica and The Markup render article text client-side — static fetches returned only the head) | Breaks static/offline reading, hurts search indexing and low-end devices; Insight Gaps must ship plain HTML article bodies[16][17] |
| R2 | Infinite scroll as primary archive ("Load More Articles", Reuters) | Unlinkable positions, hard to bookmark; filterable paginated archive instead[5] |
| R3 | Heavy scrollytelling as the only reading path (Pudding-style animation) | Unverified for low-bandwidth audience; keep as optional layer with static fallback[27] |
| R4 | SecureDrop promises a small team cannot operate | Lighthouse's honest "coming soon" is the better model[23] |
| R5 | Orphan investigations without hub/methodology links | Everything in §3–5 shows the field now treats an investigation as a linked object[22][2] |
| R6 | Copying any reference brand's visual system | Lighthouse violet, Markup navy/pink, Pudding dark mode are identity-coupled; §10 |

---

## 12. Three design directions and recommendation

All three directions assume the adopt/reject tables above; they differ in
visual voice, information emphasis and build ambition.

### Direction A — "The Case File" (evidence-forward, document-led)

- **Core idea:** every Insight Gaps output is a *dossier*: article + methodology
  + data + corrections trail as one linked unit; the homepage leads with
  investigations and a visible trust cluster (corrections, ethics, funding).
- **Visual voice:** ProPublica/ICIJ family — light background, one serif
  display face, monochrome text, single accent used only for CTAs and evidence
  markers; numbered exhibits ("Exhibit 1") for charts and documents[1][3][16].
- **Build cost:** lowest. Plain HTML, static SVG charts, no JS required beyond
  a small filter script.
- **Risk:** reads dry; data storytelling feels utilitarian.

### Direction B — "The Dark Room" (data-led, immersive)

- **Core idea:** Pudding-inspired dark canvas; every investigation is a
  chaptered visual essay with charts as the spine; archive is the hero
  (numbered issues, filter tabs)[13][27].
- **Visual voice:** dark ground, high-contrast type, animated sections with
  pause/reduced-motion support, boss-button escape.
- **Build cost:** highest — scrollytelling JS, heavy QA on low-end devices,
  real risk to the static/GitHub-Pages simplicity the ORDER.md contract
  mandates.
- **Risk:** performance on Bangladeshi mobile networks (unmeasured, but the
  load is obviously heavier); brand reads as entertainment, not watchdog.

### Direction C — "The Civic Ledger" (recommended)

- **Core idea:** A's trust architecture + B's data moments, with a local civic
  register metaphor: Insight Gaps is a *public ledger of gaps* — every
  investigation is a ledger entry (number, date, finding, method, status:
  open/answered/corrected). Homepage: latest entries + trust cluster. Article:
  highlights box → story → exhibits (static charts) → method → data → credits
  → correction anchor. Archive: filterable by topic/region/status with RSS.
  Tips page with channel ladder and verify-a-reporter. Ethics + funding page.
- **Visual voice:** light institutional base (adopt, don't copy: own palette
  and own typeface choices — e.g. a strong serif for headlines, readable sans
  for body, one accent reserved for evidence/status markers; Bengali
  (বাংলা) content supported with a proper Bengali font stack, since
  Rest of World and ProPublica both demonstrate that language variants are
  normal practice[14][20]).
- **Build cost:** moderate; entirely static; one small JS file for filters and
  theme toggle.
- **Why C over A and B:** A delivers the trust spine Insight Gaps most needs
  but under-uses the bureau's data identity; B is the wrong risk profile for a
  static, low-bandwidth, credibility-first launch. C keeps every adoption from
  §11 while making the *ledger* concept an original identity — none of the
  eight references uses a status/ledger metaphor, so it cannot read as a copy.

---

## 13. Page-by-page priorities

| Priority | Page | Contents (all static HTML unless noted) | Model |
|---|---|---|---|
| P0 | Home | mission line; latest investigations; series hubs; trust cluster (Corrections, Ethics & Funding, Methodology, Tips); search input; RSS | [1][2][29] |
| P0 | Investigation article | headline; Reporting Highlights; story; exhibits as static SVG; "How we did it" section or link; data link; contributors/credits; co-publication line; correction anchor; republish statement; theme toggle | [16][17][22] |
| P0 | Methodology archive + per-investigation methodology page | methods, data sources, "Limitations and assumptions" section mandatory | [21][10] |
| P1 | Investigation hub | project description, all stories, related methodology, partners | [3][9][22] |
| P1 | Corrections index | one dated entry per story, link back to article; in-article update notices | [11][7] |
| P1 | Tips / source safety | what-makes-a-good-tip; risk notes; channel ladder (Signal, PGP email, postal; honest "coming soon" for anything unstaffed); verify-a-reporter; expectation-setting | [20][26][23] |
| P1 | Ethics & funding | accuracy policy, donor independence, data ethics, funding sources | [7][28] |
| P2 | Archive & search | filterable by topic/tag/status; pagination (no infinite scroll); RSS | [12][13][1] |
| P2 | About / team | staff pages with per-reporter topics and contact preferences | [20] |
| P2 | Learning entry | guides/case studies in Bellingcat step-by-step style, tagged | [12][19] |

---

## 14. Acceptance tests

Concrete, runnable checks for the rebuild; each references the pattern it
enforces. (These are tests for the implementation phase, not claims about the
reference sites.)

1. **Plain-HTML bodies:** every article's full text present in the initial HTML
   document (curl check), no client-side body injection — enforces R1[16][17].
2. **Trust linkage:** every investigation article has: methodology link, data
   link or explicit "no public data" note, credits, and an update/correction
   anchor — enforces A3/A5/A12.
3. **Corrections index integrity:** every correction entry has story title,
   link, and date; `verify` script counts entries vs. in-article notices —
   enforces A4[11].
4. **Limitations mandatory:** every methodology page contains a
   "Limitations" heading, else the build fails — enforces A3[21].
5. **Tips page hygiene:** no third-party analytics/tracker scripts on the tips
   page; channels listed in a ladder with plain-language risks — enforces A7
   and mirrors the privacy posture of the reference tips pages[20][23].
6. **Responsive floor:** at 360px and 768px widths, no horizontal scroll
   (`scrollWidth ≤ innerWidth`), body font ≥ 16px, article text ≥ 17.5px —
   matches the observed floor in §9.
7. **Keyboard + reduced motion:** all interactive elements keyboard-operable;
   animations respect `prefers-reduced-motion`; skip-link present — enforces
   A11/A14-adjacent behavior observed at the references[27][16].
8. **Contrast:** all text/background pairs ≥ 4.5:1 (tool-checked against the
   final palette) — new test, not a borrowed claim.
9. **Search works:** a known story title and a known tag both return that story
   from the archive filters/search — enforces A8/A9[12].
10. **No route deletion:** every pre-rebuild route either maps to a rebuilt
    page or is listed in the exclusions ledger — per ORDER.md acceptance.
11. **Data integrity:** investigation datasets referenced by articles are
    byte-identical to the pre-rebuild files — per ORDER.md.

---

## 15. Limitations and open items

- **Vision-model analysis** completed for ProPublica only; the upstream vision
  service rate-limited the other six screenshots (raw captures are preserved in
  `editorial-sources/screenshots/` for later analysis). Visual claims for those
  orgs rest on computed CSS + DOM evidence.
- **No performance/accessibility audit** of reference sites was performed; none
  is claimed.
- **Rest of World** was studied at homepage level only (no article page
  capture); its article-layer patterns are therefore not asserted.
- **Reuters Graphics** story-level capture is one page (Diversity Report); its
  scrollytelling behavior is inferred from structure, not interactively tested.
- **Two ProPublica URLs** (corrections-policy, data-store) 404'd during
  research; correct equivalents were used instead (corrections index; Data
  Store not re-fetched — flagged as optional follow-up, not required for this
  report).
- All observations are point-in-time (Nov 17, 2026). Reference sites change.

---

## Sources

[1] https://www.propublica.org — ProPublica homepage
[2] https://themarkup.org — The Markup homepage
[3] https://www.icij.org — ICIJ homepage
[4] https://www.bellingcat.com — Bellingcat homepage
[5] https://www.reuters.com/graphics — Reuters Graphics index
[7] https://themarkup.org/ethics — Ethics Policy – The Markup
[9] https://www.icij.org/investigations — Investigations Archives - ICIJ
[10] https://www.lighthousereports.com/methodology — Methodologies Archive - Lighthouse Reports
[11] https://www.propublica.org/corrections — Corrections — ProPublica
[12] https://www.bellingcat.com/resources/how-tos — Guides - bellingcat
[13] https://pudding.cool — The Pudding
[14] https://restofworld.org — Rest of World - Reporting Global Tech Stories
[16] https://www.propublica.org/article/ectopic-pregnancy-deaths-doubled-analysis — Ectopic Pregnancy Deaths Have Nearly Doubled. It’s Worse in Abortion-Ban States. — ProPublica
[17] https://themarkup.org/pixel-hunt/2026/09/14/how-tiktok-and-google-ended-up-with-information-about-doctors-appointments-around-the-world — How TikTok and Google ended up with information about doctors’ appointments around the world – The M
[18] https://www.icij.org/investigations/cancer-calculus/pharma-giants-pay-millions-to-russian-distributor-entangled-in-corruption-allegations-to-win-cancer-drug-business — Pharma giants pay millions to Russian distributor entangled in corruption allegations to win cancer
[19] https://www.bellingcat.com/resources/how-tos/2026/06/30/burning-forests-tools-for-tracking-and-reporting-wildfire-damage — Burning Forests: Tools for Tracking and Reporting Wildfire Damage - bellingcat
[20] https://www.propublica.org/tips — How to Contact ProPublica or Send a Tip Securely — ProPublica
[21] https://www.lighthousereports.com/methodology/west-bank-explainer — How we measured the impact of movement restrictions in the West Bank - Lighthouse Reports
[22] https://www.lighthousereports.com/investigation/chokepoints-suffocating-the-west-bank — Chokepoints: Suffocating the West Bank - Lighthouse Reports
[23] https://www.lighthousereports.com/got-a-story — GOT A STORY - Lighthouse Reports
[24] https://www.bellingcat.com/contact — Contact - bellingcat
[25] https://www.reuters.com/graphics/DIVERSITY-REPORT/2024/xmpjbgdrapr — Reuters Diversity Report 2024
[26] https://www.icij.org/leak — Leak to us - ICIJ
[27] https://pudding.cool/2026/11/pi — The Afterlife of Pi
[28] https://www.bellingcat.com/about/funding-and-how-to-support-bellingcat — Funding and How to Support Bellingcat - bellingcat
[29] https://www.lighthousereports.com — Lighthouse Reports homepage
