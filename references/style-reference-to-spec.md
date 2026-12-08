# Style Reference to `style.md`

Use this procedure when the user provides an existing `style.md`, a reference PPT/PDF,
slide screenshots, or asks to learn from named presentation examples. The goal is to
turn recurring visual evidence into instructions another renderer can follow.

## Elicit and iterate on style preference

Start this stage only after the user has confirmed the three-field manuscript. Ask
whether they have a preferred PPT style and invite any useful reference: a short text
description, existing `style.md`, PPT, PDF, image/screenshot, or public link. Don't
make them answer a separate design questionnaire when a reference already conveys the
preference.

- **They provide a reference or clear preference:** use the extraction procedure below
  to create a first `style.md` and representative preview for review.
- **They have no preference:** offer a small set of distinct, topic-relevant visual
  directions in plain language. When useful, show real references or a preview using
  their manuscript, then ask which direction feels right. Do not force a fixed count
  of options. Every time you present directions or previews, explicitly invite the
  user to upload a template (PPT/PDF/image), share a link, or describe their desired
  style in their own words in that same message or selection interface. These are
  equally valid ways to proceed, even if references were invited earlier; do not
  require the user to pick a preset before accepting their own reference.
- **They reject the proposal or preview:** ask what feels wrong and accept a free-form
  description or new text/image/PPT/PDF/link reference. Update the specification and
  preview, then repeat until they approve `style.md`.

Suggested wording alongside visual options: “这些方向仅供参考。你也可以上传喜欢的 PPT、PDF 或截图，发送参考链接，或者直接描述想要的感觉，例如简洁商务、深色科技、杂志排版；也可以说明想保留或避开的元素。我会据此调整，形成 style.md 给你确认。”

The style gate is approval of the concrete `style.md`; a verbal preference alone is
not a reason to skip showing the resulting specification, unless the user asks to
continue directly.

## Route by input type

| Input | Extraction |
|---|---|
| Existing `style.md` | Read it as the starting specification. Preserve explicit rules; flag only conflicts with the requested deck or renderer. |
| Reference PPTX | Run `scripts/extract_materials.py` for slide text, then inspect representative pages visually. If a page is available as an image, run `scripts/extract_style.py` to measure its palette. |
| PDF or slide image | Render/select representative pages, inspect them visually, and run `scripts/extract_style.py <image>` for measured palette values. |
| Named public example | Research the source deck/page, record a direct link and page number, then extract transferable visual conventions. |

`extract_style.py` currently measures raster-image colors only. It does not infer
fonts, layout, type hierarchy, chart semantics, or icon rules. Those must be visually
inspected and written down; do not describe them as script-extracted facts.

## Repeatable extraction steps

1. **Choose representative pages.** Include a cover and 2–4 different content pages
   where possible (for example, a data page, a capability/framework page, and a
   roadmap). Do not infer the full system from one unusual page.
2. **Measure objective properties.** Capture canvas ratio, dominant/background and
   accent colors, visible type sizes, and repeated margins/alignments where measurable.
   Use extracted HEX values rather than guessing. Preserve the original values in a
   source note; adjust for contrast only as an explicit adaptation.
3. **Record visual observations.** Note title/body hierarchy, Chinese/Latin font
   character, alignment, whitespace density, header/footer and page numbering,
   recurring layout patterns, chart conventions, icon style, line weight, and the
   use of imagery. Distinguish repeated rules from one-off decorations.
4. **Translate observations into rules.** Write concise instructions that another
   model can execute. Describe relationships (e.g. “large claim left, evidence chart
   right, source at lower edge”) rather than vague labels such as “professional” or
   “techy”. Map each slide in `outline.md` to a suitable layout family without
   changing its approved wording.
5. **Mark evidence and uncertainty.** In `style.md`, tag each rule as measured,
   observed, inferred, or adapted. Cite the file/page or public URL. If references
   conflict, report the variants and choose a consistent system; do not average them
   blindly.
6. **Check feasibility.** Compare the requested visual language with the renderer's
   supported editable objects. State a specific fallback for unsupported effects
   (e.g. replace a gradient with solid fields); retain diagrams and labels as editable
   objects wherever possible.
7. **Make a representative preview.** Use an approved real slide's title, lead, and
   content to render one representative page (or a second page if the deck has a
   materially different layout). Compare it to the reference, revise `style.md`, and
   ask the user to confirm the specification before generating the complete deck.

## Persist components before generation

Follow [component-library.md](component-library.md) to save the recurring structures
needed by this deck in `components.json`, keep reference images and required assets
in `style-assets/`, and build an editable representative sample when rendering is
available. Link the component IDs, files, and page bindings from `style.md`; review
them as part of the same style approval. Definitions alone are not a callable library:
stage 3 must persist and reuse their renderer implementation.

## `style.md` minimum schema

Make the confirmed rules renderer-ready: use exact HEX colors, font family and sizes,
canvas ratio, margins or grid, spacing, recurring component treatments, and a layout
family/focal point for every page that needs a specific treatment. Keep measurable
values separate from visual observations and adaptations. The stage-3 model maps
these rules to page geometry; the renderer applies those explicit values and does not
infer missing design decisions from vague prose.

```markdown
# <Deck title> — style specification

## Source and confidence
- Reference: <filename/page or linked deck/page>
- Measured: <palette / dimensions / repeated numeric properties>
- Observed: <typography / alignment / layout / chart / icon rules>
- Adapted or uncertain: <changes, approximations, confidence>

## Global system
- Canvas and safe area:
- Background and color tokens: <HEX values and roles>
- Typography: <font stack, title/body/lead/caption hierarchy>
- Alignment, spacing, whitespace, dividers, corner treatment:
- Header/footer/page number:

## Layout and visual grammar
- Title + lead treatment:
- Evidence/data page:
- Comparison/framework page:
- Roadmap/process page:
- Chart, icon, and image rules:

## Reusable components
- Definitions: components.json
- Reference images and assets: style-assets/
- Representative sample: component-sample.pptx (or explicitly unverified)
- Component IDs and intended uses: <only those needed by this deck>

## Page mapping
- Component instances and manuscript bindings: components.json pages
- P1: <layout family and visual focal point>
- P2: <layout family and visual focal point>
- <continue for pages where a specific treatment matters>

## Editable implementation and fallbacks
- Native editable objects:
- Unsupported effect → fallback:
```

Only include layout families that fit the manuscript. A style reference does not
authorize copying another deck's wording, proprietary artwork, or company-specific
data. Borrow visual principles and rebuild them around the user's own content.
