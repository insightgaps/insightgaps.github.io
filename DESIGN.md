---
version: alpha
name: Insight Gaps Civic Ledger
description: Evidence-led editorial design with readable scroll narratives.
colors:
  primary: "#152d2b"
  secondary: "#52615f"
  tertiary: "#ab2739"
  neutral: "#fafcfb"
  surface: "#ffffff"
  soft: "#eaf1ee"
  border: "#c6d2cd"
typography:
  h1:
    fontFamily: Georgia
    fontSize: 4.5rem
    fontWeight: 400
    lineHeight: 1.02
    letterSpacing: "-0.045em"
  body-md:
    fontFamily: Georgia
    fontSize: 1.125rem
    fontWeight: 400
    lineHeight: 1.75
  label:
    fontFamily: Arial
    fontSize: 0.875rem
    fontWeight: 600
    lineHeight: 1.5
rounded:
  sm: 3px
  md: 8px
spacing:
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    padding: 12px
  button-primary-hover:
    backgroundColor: "{colors.tertiary}"
    textColor: "{colors.surface}"
  article:
    backgroundColor: "{colors.neutral}"
    textColor: "{colors.primary}"
  secondary-copy:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.secondary}"
---

## Overview
Insight Gaps is an investigative bureau, not a software startup. The primary site surface is Explore; reports are Learn. White paper and green-black ink give the reporting a distinct calm frame. Crimson identifies corrections, active reading and focused actions. Real claim identifiers organize evidence; decorative sequence numbers do not fill empty space.

## Colors
Use the exact tokens above. Neutral background is nearly white, not the warm-cream/terracotta template. The dark opening area is restricted to report introductions and a single homepage feature; the reading body remains light. Labels never rely on color alone. Text/control contrast is computed in tests.

## Typography
Georgia is deliberate: a highly legible editorial serif already present on Windows/macOS, with no font request or unstable fallback. Arial supplies quiet compact navigation and metadata. No math-font body type, tiny all-caps blocks or overtracked labels. Prose max 65 characters. Fluid display 2.75–6rem; mobile prose 18px. Existing legacy pages keep readable type with scoped overrides.

## Layout
Homepage: large asymmetric mandate at left, compact bureau/evidence directory at right, then a featured visual story and two differently weighted related stories. Archive: true filterable list with topic, title and evidence links, not repeated feature tiles. Reports: full-width visual introduction, explicit corrections summary, chapter navigation, then alternating prose/sticky figures. Ordinary page scrolling drives reading progress; chapter text never disappears. At <=900px, figures and narrative stack in document order. At <=600px, navigation becomes a native disclosure.

## Elevation & Depth
No shadows or glass. Separation comes from whitespace, fine rules and contrast. Images never carry unreadable overlay prose. Sticky elements stay below navigation, never cover focused content.

## Shapes
3px control corners and restrained 8px figure containment. No universal pill cards. Status labels may be small pills because they communicate a discrete state.

## Components
Shared header/footer, native navigation disclosure, investigation feature, result list, chapter contents, chapter section, sticky figure, accessible data table, citation line, limitations panel, correction record and clear contact actions. Exact component implementation is shared in templates/editorial and assets/css/editorial.css.

## Data and package boundary
- Keep investigation and commercial analysis separate. `/analysis/property-preservation/` and all application descendants stay verbatim; `/analysis/` links to the existing, labelled fictional demo.
- The build may package only four named public aggregates: `data/BD-INV-001.csv`, `BD-INV-002.csv`, `BD-INV-003.csv`, and `blood_routes_accidents.json`. The latter holds 2,331 coordinate/count records; bus-name and operator fields are null across all records. Re-review coordinate publication before any production rebuild.
- Never copy the full `data/` tree. Exclude `cases.json`, `leads.json`, `monthly.json`, `osm_schools.geojson`, private master evidence, and the internal geoverification report. Exclude them from search too.
- Preserve existing public route paths and the locked GitHub Pages production configuration. No post, push or DNS change.

## Implementation checks
- All four reports retain chapters, corrections, methods, limitations, source notes and semantic tables with JavaScript disabled.
- The Missing Variable remains `noindex,nofollow`, keeps its own canonical route, and makes no individual-risk prediction.
- At 320/390/768/1440px: no accidental page overflow; figures stack at narrow widths; keyboard disclosure works; focus is visible.
- Reduced-motion and print styles are provided. Lab checks do not constitute field Core Web Vitals or WCAG conformance.

## Do's and Don'ts
- Do show the date, status, method and evidence for each story.
- Do label provided AI illustrations as illustrations, not documentary photography.
- Do preserve no-JS, reduced-motion, print and explicit reading mode.
- Do use opacity/animation only for emphasis on already readable elements.
- Don't invent verified status, security capabilities or new source facts.
- Don't change report dates just because presentation changed.
- Don't require a complex runtime or external analytics for reading.
