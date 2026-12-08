# Style Reference to `style.md`

Use this procedure when the user provides an existing `style.md`, a reference PPT/PDF,
slide screenshots, or asks to learn from named presentation examples. The goal is to
turn recurring visual evidence into instructions another renderer can follow.

## Elicit and iterate on style preference

Start this stage only after the user has confirmed the three-field manuscript.
Call this “确定 PPT 的视觉风格” in user-facing conversation. The agent creates
`style.md` from the discussion; never open by asking the user to upload or write
one. If they voluntarily supply an existing specification, accept it as input.
Invite a PPT/PDF template, slide image/screenshot, link, or plain-language description.
Reuse preferences already conveyed by references; ask only about meaningful gaps.

### Make the aesthetic decision visible

This stage determines the presentation's aesthetic, not just its palette. The user
chooses the intended visual expression; the model owns its technical implementation.
Do not reduce a style choice to changing colors on the same layout, or treat selecting
a preset name as approval of a concrete design.

Present a concise visual proposal with a recommendation and meaningful alternatives
when preferences are unresolved. Distinguish what the user will actually see:

| Expression | What changes on the page | Suitable emphasis |
|---|---|---|
| 图形即语言 | Use spatial relationships, scales, sequences or connections to express comparisons, processes and structures. Text labels and explanations remain visible inside or alongside editable diagrams. | The reader sees the relationship before reading the explanation. |
| 图文均衡 | Pair explanation with a chart, diagram or image that contributes evidence or meaning. | Reading and visual interpretation support each other. |
| 文字表达为主 | Use clear typography, hierarchy and restrained visual emphasis; diagrams appear only where useful. | Detailed reasoning or independently readable material. |

Whitespace is a separate choice, not a synonym for graphics-led: a diagram can be
crowded and a text-led page can feel spacious. Describe the visible result, e.g.
“一个主视觉，组间空隙明显，少边框” versus “信息更紧凑，方便逐项查阅”. Infer a
reasonable starting point from the task and reference; ask only for a meaningful
remaining decision. Do not send the entire dimension table as a questionnaire.

Use the same approved real content for comparable previews, preferably a content
page with a relationship or data rather than only a cover. Show a viewable sample
alongside the short proposal so the user can judge expression, density and whitespace.
If preferences are clear, show one proposed sample; if comparison is useful, show
visibly distinct alternatives without forcing three. Reference templates are welcome
at every choice point. State when a browser preview is only a sketch; an actual PPTX
sample remains necessary for final fidelity checks. If rendering is unavailable,
show the closest available reference/layout sketch and disclose what is unverified.
The user can explicitly waive preview or delegate the choice; do not create an extra
approval loop after they have approved the concrete proposal.

Summarize the chosen proposal in ordinary language, for example: “正文以图形讲关系，
留白较多，每页一个重点，文字用作说明；采用深蓝与青绿，避免装饰性小图标和满页卡片。
下面这页是实际内容的样板。你可以按这个方向继续，也可以直接说哪里想改，或发喜欢的参考。”
This is an example of a possible choice, not the default for every deck.

Record the approved proposal, sample path, applicable page types and explicit
exceptions in `style.md`. Preserve the distinction between user choices and
model-proposed implementation values: the model may choose geometry and tokens to
realize the direction, but cannot silently replace that direction. A new reference
updates the proposed plan; it does not silently override a previously approved one.

### Guide the choices with concrete examples

Explain the visual choices in familiar language. Start with a recommendation based
on the audience, presentation setting, and confirmed manuscript, then offer ways to
adjust it. Ask about unresolved choices in small batches, not a technical design
questionnaire. “I don't know; recommend something” is a valid answer: propose a
concrete direction and show it for review rather than asking for design terminology.

| Choice | Plain-language guidance | What the agent records |
|---|---|---|
| Text and graphics balance | “更希望文字说明为主、图文均衡，还是用图表/流程图/示意图讲清楚、文字辅助？” Explain that graphics include meaningful charts, relationships and diagrams, not just decorative pictures. | A deck default, permitted page-type exceptions, and how approved body copy stays visible. |
| Reading density | “更像现场讲解的大字简洁版，还是发给别人也能独立看懂的详细版？” Use the already known delivery setting when available. | Text density, type hierarchy, whitespace and layout constraints. |
| Overall feel | Offer topic-relevant examples such as restrained business, dark technology, or editorial layouts, and show references if labels are insufficient. | Palette, typography, component language and visual focal points. |
| Reference and dislikes | “有喜欢的 PPT、PDF、截图或链接可以发来，也可以描述喜欢和不喜欢的地方。” Invite this alongside any offered options. | Evidence, preferred elements, and exclusions. |

For text/graphics balance, approximate examples such as text-led (about 70/30),
balanced (about 50/50), and graphics-led (about 30/70) can help explain the choice.
They describe visual emphasis within the content region, not a compulsory pixel
quota or word-count ratio. Treat embedded chart/diagram labels as part of that
visual structure, not twice as text and graphics. Do not add decorative images to
hit a ratio, and do not force a text-only page or a data table into the same split.

A graphics-led preference does not authorize deleting, shortening or replacing
approved copy with unlabeled icons. Keep the exact wording in suitable editable
objects. If the requested density truly requires changes to copy or page count,
return to the manuscript stage for approval before proceeding.

Suggested opening when preferences are missing: “接下来确定 PPT 的样子。我建议这份汇报用简洁商务风，正文图文均衡：重点用图表和示意图讲清楚，说明文字保留。你更喜欢文字说明为主、图文均衡，还是图形为主？如果有喜欢的 PPT、PDF、截图或参考链接，可以直接发来；也可以描述想要的感觉。不确定的话，我可以先用一页实际内容做个样板给你看。” Adapt the recommendation to the actual task; do not always recommend this same style.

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

Suggested wording alongside visual options: “这些方向仅供参考。你也可以上传喜欢的 PPT、PDF 或截图，发送参考链接，或者直接描述想要的感觉，例如简洁商务、深色科技、杂志排版；也可以说明想保留或避开的元素。我会据此调整，整理成视觉方案和样板给你确认。”

The style gate is approval of a concrete visual plan, recorded by the agent in
`style.md`. Present a readable summary of text/graphics balance, density, colors,
type and components, with the viewable sample described above unless waived. The file may be
linked for reference; users need not read Markdown or understand implementation
fields to approve the visual plan. Record their approval against that specification.
A verbal preference alone does not replace this review unless they authorize
continuing directly.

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

## Approved visual direction
- User choices: <expression, whitespace, density, overall feel, exclusions>
- Approval: <actual user response and the proposal it approves; do not prefill>
- Sample: <relative path, renderer, and verified/unverified status>
- Rules: <ID, user intent, implementation constraint, applicable pages, visual check>
- Exceptions: <specific pages and reason; no silent global override>

## Source and confidence
- Reference: <filename/page or linked deck/page>
- Measured: <palette / dimensions / repeated numeric properties>
- Observed: <typography / alignment / layout / chart / icon rules>
- Adapted or uncertain: <changes, approximations, confidence>

## Composition and reading experience
- Text/graphics emphasis: <default, plain-language rationale, optional approximate ratio>
- Reading density and viewing setting:
- Whitespace: <safe area, group spacing, density target, and sample reference>
- Page-type exceptions and approved-copy preservation:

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
