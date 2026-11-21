# Scrollytelling report authoring contract

Write one JSON object per report under editorial/reports/<slug>.json. Plain-text strings, NO HTML. Existing sources only, no invented findings. Required schema:

```json
{
  "slug": "blood-routes",
  "id": "BD-INV-001",
  "title": "Blood Routes",
  "label": "Road safety",
  "status": "Published investigation",
  "published": "2026-05-26",
  "revised": "2026-09-03",
  "dek": "Specific, measured framing without new allegation.",
  "intro": ["Opening paragraph.", "A second paragraph."],
  "image": "/assets/img/hero-blood-routes-gemini.jpg",
  "image_alt": "Clearly describe illustration, not documentary photograph.",
  "theme": "red",
  "chapters": [
    {
      "id": "counting",
      "title": "A descriptive chapter heading",
      "kicker": "Counting",
      "paragraphs": ["Substantive narrative, not fragment slogans."],
      "chart": "/assets/img/charts/blood-gap.svg",
      "chart_alt": "Describe graph and limits.",
      "caption": "Population, period, scope and caveat.",
      "table": {"caption": "Accessible data underlying the chart", "headers": ["Measure", "Value"], "rows": [["Series", "value"]]},
      "sources": [{"label": "R-01 · claim register", "url": "/claims/BD-INV-001.json"}],
      "source_note": "Which exact claim or source lines support this chapter."
    }
  ],
  "limitations": ["Concrete limitation, no generalized disclaimer."],
  "methodology": ["How the existing reporting was assembled; do not invent a new audit."],
  "corrections": [{"date": "2026-09-03", "text": "Specific preserved correction."}],
  "resources": [{"label": "Evidence appendix", "url": "/investigations/blood-routes/evidence/", "note": "What reader gets."}],
  "related": ["the-impunity-machine", "the-lead-belt"],
  "provenance": ["claims/BD-INV-001.json", "data/BD-INV-001.csv", "corrections/index.html"],
  "editorial_review": ["Contradiction to flag rather than silently promote."]
}
```

Use 5–8 chapters, 700–1300 substantive words per primary investigation if sources support it; synthesis may be shorter. Each chapter >=2 real paragraphs, real existing chart when it fits; empty chart string permitted for a textual methods chapter. Chart's period, unit, population and any caption caveats must agree with the source, not an invented nice-looking series. Use tool arithmetic for calculations. CSV/claims/corrections take precedence over stale main-page slogans when conflict is explicit; preserve issue in editorial_review.

The Missing Variable: id `SYNTHESIS-001`, status `Interpretive synthesis · editorial review`, published/revised empty unless justified, theme blue, no invented fourth investigation. Summary compares institutions without claiming person-level causation. Link each underlying report and its evidence; preserve prior draft in backup. `noindex: true`.

Do not edit claim registers, datasets, correction log or other agent files. Parent renders all JSON into HTML. Writers save a companion docs/redesign/reports/<slug>-provenance.md with decisions and source map, then run json parse and chart/link existence checks. Final return identifies exact files, chapter/word counts and uncertainty.
