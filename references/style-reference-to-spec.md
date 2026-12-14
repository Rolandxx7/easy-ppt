# Style Reference to `style.md`

Use this procedure when the user provides an existing `style.md`, a reference PPT/PDF,
slide screenshots, or asks to learn from named presentation examples. The goal is to
turn recurring visual evidence into instructions another renderer can follow.

Follow stage 2 of [interaction-flow.md](interaction-flow.md). The user chooses the
deck-wide visual language once; the model owns individual page design under it.
Representative samples demonstrate the language, rather than fixing every page's
composition. Technical files and implementation checks add no approval stage.

## Elicit and iterate on style preference

Start this stage after the detailed manuscript is settled under the user's actual
approval or explicit manuscript delegation.
Call this “确定 PPT 的视觉风格” in user-facing conversation. The agent creates
`style.md` from the discussion; never open by asking the user to upload or write
one. If they voluntarily supply an existing specification, accept it as input.
Invite a PPT/PDF template, slide image/screenshot, link, or plain-language description.
Reuse preferences already conveyed by references; ask only about meaningful gaps.

For bundled visual references, read [style-library.md](style-library.md). It supplies
34 design recipes and 12 source sample images with a compact catalog and offline
gallery utility. Use only a few candidates at a time. A source example is not a
sample made with the user's approved copy. Custom references remain equally valid.

### Confirm the global visual language once

Present the proposed global visual systems, actual same-page samples when
available, a recommendation, and ways to modify or provide references together.
One clear choice confirms the global language. Do not require an abstract
pre-selection followed by another approval of the same direction's actual sample.

If no direction has been explicitly selected for this deck, derive a small set of
concrete global visual systems from the approved manuscript using
[style-ranking.md](style-ranking.md). Create the internal provisional style.md
and representative samples needed to make the choices visible. Show those samples
with concise differences in typography, graphic language, color roles, whitespace,
density, and overall feel, recommend one, and invite a reference or free-form
change. Then wait for a clear choice or delegation. Provisional files are not
user approval. Do not ask an empty “what style?” question.

A use case, audience, profession, generic “make it look good”, supplied manuscript,
or the Skill's own management-report reference does not establish a chosen style.
“内容可以，继续” approves content only when the preceding item was a manuscript.
Explicit preferences/references must be user-provided for the current deck; do not
invent a selection by inferring it from the topic or reusing another project's style.

If a user has already clearly selected the current template or direction, use that
choice and check the implementation without another approval solely for a new
sample or technical file. If they explicitly delegate visual choices (“风格你定”,
“不用选风格，直接做”), use that scope without asking again. “推荐一下” requests
recommendations, not automatic approval.
A reference may still need clarification about which features to borrow; do not
turn this into a long questionnaire.

When the shown actual sample already expresses the visual proposal, the user's
choice confirms it: reuse that sample without a second confirmation. If the later
implementation must materially replace the agreed global visual language, show the concrete
alternative and follow the user's existing authorization or obtain a new choice.
For v3, record the actual visual reply/delegation with confirm_style.py before full
generation. Candidate style.md files are provisional; their existence, default
parameters and successful builds never constitute user approval.

### Derive the three styles; never use fixed expression-mode slots

Read [style-ranking.md](style-ranking.md). A/B/C are the current recommendations, not permanent templates. Each candidate combines a specific typographic character, composition/whitespace, palette roles and main visual around this deck's actual content. Explain which source relationships, audience and viewing context support each recommendation; a generic “professional and clean” reason is insufficient. Do not maintain a mandatory numerical confidence ledger.

Graphics-as-language applies across all three styles: semantic structures carry the approved information with concise labels; avoid decorative icons plus full copied paragraphs. The three options must not be “graphics-led / balanced / text-only”, or three renamed argument structures. Text density and graphic balance are parameters within each style, with necessary page-type and explicit user exceptions. Score does not approve a direction for the user.

### Derive this deck's design parameters before rendering candidates

Follow [visual-taste.md](visual-taste.md): use current content relationships, information density, audience/viewing context and actual brand/reference constraints to derive typography, spacing, whitespace, color roles and graphic structure. The guardrails stay consistent; concrete values are project-specific. Presets provide hypotheses, not finished parameter sets. Capture a short evidence → design judgment → specific tokens → sample verification table in style.md. Existing context is enough for routine choices; do not add a technical questionnaire or approval gate.

A restrained direction normally begins with a coherent spacing scale and one main accent, with necessary category/status colors retained. This does not force every user style into minimalism. Never import UI petite typography, fixed prompt lengths or fixed color-area quotas into PPT. Derive globally coherent tokens once, validate the real content sample, then reuse them with explicit page-type exceptions.

### Make the aesthetic decision visible

This stage determines the deck-wide aesthetic. The user chooses its visual
language; the model owns each page's visual design and technical implementation.
Do not reduce a style choice to changing colors on the same layout, or treat selecting
a preset name as approval of a concrete design.

Present a concise visual proposal with a recommendation and meaningful alternatives
when preferences are unresolved. Distinguish what the user will actually see:

Show concrete named visual systems and their content-specific reasons, not a table of expression modes as the user's three style options. Use the model-assessed order with stable A/B/C labels. Every eligible style must describe how graphics carry real information in its own visual language. Clear preferences, specific reference adoption, requested counts and explicit delegation take precedence over the default top-three comparison.

Whitespace is a separate choice, not a synonym for graphics-led: a diagram can be
crowded and a text-led page can feel spacious. Describe the visible result, e.g.
“一个主视觉，组间空隙明显，少边框” versus “信息更紧凑，方便逐项查阅”. Infer a
reasonable starting point from the task and reference; ask only for a meaningful
remaining decision. Do not send the entire dimension table as a questionnaire.

### Portable presentation of choices and samples

Use a small same-page comparison rather than rendering multiple complete decks:

1. **One shared page, one image per direction.** After manuscript approval, the
   agent chooses one representative content page with useful text/graphics
   relationships. Do not ask the user to pick the sample page by default. If the
   manuscript has five pages, compare that one page in three visual directions:
   three candidate images, not three five-page decks. Do not generate every page
   for each direction. A cover-only deck uses its actual page instead.
2. **Show alternatives together.** When visuals can be rendered and no direction
   is yet chosen, normally show three visibly different treatments side by side,
   with concise descriptions and a recommendation. Explain layout, typography,
   color and main visual differences, as well as whitespace and text/graphics
   balance. Aim for differences in at least three of those four visual dimensions;
   keep explicit user/brand constraints even if they limit differences, and explain
   those shared constraints. Identical boxes with swapped colors are inadequate.
   Two directions or one concrete proposal are appropriate when requested or when
   preferences already narrow the choice; never manufacture a third for its own sake.
3. **Make comparison fair and portable.** Every candidate expresses the same approved information, with the same slide size and underlying facts. On-screen wording may differ within the approved expression strategy; all default candidates use meaningful semantic graphics and complementary text. Do not reserve full-copy text as a fixed third option. Preserve all independent facts, qualifications and explicitly protected wording. Show the user that choosing a direction also chooses this expression strategy, rather than unfairly hiding information in the prettier option. Show images inline
   where supported, or use the offline comparison page described in
   [style-library.md](style-library.md). Package complete candidate images with the gallery command: show the generated static overview plus independent original links, then list matching A/B/C names and characteristics in chat. The optional page stacks on narrow screens and only enlarges images; it has no selection/submission buttons. Keep choices.json as the option registry; only an actual user chat reply or documented native-choice response confirms a selection. Without rendering, offer the
   text options and custom-reference invitation without inventing sample images.
4. **Confirm once, then apply to all pages.** Resolve letters, names, clear descriptions and mixed requests against the current choices.json; record chosen direction(s) and modifications. Clarify only ambiguous references, never infer approval from a local click. Accept the user's choice or edits in
   chat; finalize `style.md` from the confirmed visual proposal and generate the
   full deck only afterward. Do not require a separate verbal pre-selection before
   showing the comparison when the brief supports rendering it directly. A selected
   actual-content sample can approve the proposal without another identical review.
   Reference-library images are only early inspiration, not actual-content samples.

Choose how to produce the candidate using [image-ideation.md](image-ideation.md).
When image ideation is useful, prefer actual host image tools; if absent or unusable,
proceed with host slides or local code rather than requesting keys or installing
another image service. Precision-heavy text/data samples can use code directly.
This changes the rendering path, not the requirement to offer/confirm visual choices.

| Capability/path | Show the user | State of evidence |
|---|---|---|
| Host image generation used for visual exploration | One image sketch per candidate, with the same approved content | Label “风格效果草图”; no claim of editable objects or exact text without checking. Repair bad text with code where possible. |
| Host editable PPTX or local code, plus actual page rendering | One built sample page rendered to an image | Closest evidence of final PPT behavior; still inspect the full final deck. This path also works when image generation is absent. |
| HTML rendering only | A page preview or rendered image built from approved content | Label “排版效果草图，最终 PPT 排版还需核验”. |
| No visual renderer | Plain-language directions, spatial sketch, or accessible source references | State what is unrendered; do not fabricate files or skip the user's style choice. |

Reference templates remain welcome at every choice point. A sample is an aid to
approving the visual proposal, not an additional approval after the user already
approved that same proposal and sample. Respect explicit preview waivers and visual
delegation. When only a sketch was available, record that status in `style.md` and
complete actual PPTX visual QA when capable; do not claim the sketch proved fidelity.

Summarize the chosen proposal in ordinary language, for example: “正文以图形讲关系，
留白较多，每页一个重点，文字用作说明；采用深蓝与青绿，避免装饰性小图标和满页卡片。
下面这页是实际内容的样板。你可以按这个方向继续，也可以直接说哪里想改，或发喜欢的参考。”
Semantic graphics and the [shared aesthetic baseline](aesthetic-baseline.md) apply across the derived styles; this example is not a permanently reserved candidate or palette.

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
| Text and graphics balance | Explain through each actual style sample which source relationships become diagrams, how labels are condensed and where fuller explanations remain. Graphics-as-language is shared, not one of the three style names. | Each style's expression policy, page-type exceptions and complete information mapping. |
| Reading density | “更像现场讲解的大字简洁版，还是发给别人也能独立看懂的详细版？” Use the already known delivery setting when available. | Text density, type hierarchy, whitespace and layout constraints. |
| Overall feel | Offer topic-relevant examples such as restrained business, dark technology, or editorial layouts, and show references if labels are insufficient. | Palette, typography, component language and visual focal points. |
| Reference and dislikes | “有喜欢的 PPT、PDF、截图或链接可以发来，也可以描述喜欢和不喜欢的地方。” Invite this alongside any offered options. | Evidence, preferred elements, and exclusions. |

For text/graphics balance, approximate examples such as text-led (about 70/30),
balanced (about 50/50), and graphics-led (about 30/70) can help explain the choice.
They describe visual emphasis within the content region, not a compulsory pixel
quota or word-count ratio. Treat embedded chart/diagram labels as part of that
visual structure, not twice as text and graphics. Do not add decorative images to
hit a ratio, and do not force a text-only page or a data table into the same split.

A confirmed graphics-led sample authorizes the demonstrated condensation and semantic transformation, not loss of information. Use short labels and meaningful editable structures rather than repeating paragraphs beside decorative icons. Follow [content-expression.md](content-expression.md): protect facts, values, units, qualifications and explicit verbatim requirements. Handle substantive content changes within the user's actual modification authority; ask only for new unresolved decisions. Authorized expression edits need no new manuscript gate.

Suggested opening structure: briefly state the viewing context, show the same-page samples, name the derived global visual systems, explain their differences, recommend one, and invite a clear choice, modification, or reference. Use stable labels and do not require a numerical confidence ledger or a large candidate pool.

- **They provide a current-task reference or explicit preference:** use it to build
  a concrete proposal and sample. If adoption is unresolved, confirm the global
  direction once; if already clearly selected or delegated, proceed under it.
- **They have no preference:** offer a small set of distinct, topic-relevant visual
  directions in plain language. When useful, show real references or a preview using
  their manuscript, then ask which direction feels right. Do not force a fixed count
  of options. Offer the option to provide a template (PPT/PDF/image), a link, or a
  free-form description alongside the choices when meaningful alternatives remain
  unresolved. These are
  equally valid ways to proceed; do not
  require the user to pick a preset before accepting their own reference.
- **They reject the proposal or preview:** ask what feels wrong and accept a free-form
  description or new text/image/PPT/PDF/link reference. Update the specification and
  preview, then resolve the global direction in chat; do not ask them to approve a
  technical file.

Suggested wording alongside visual options: “这些方向仅供参考。你也可以上传喜欢的 PPT、PDF 或截图，发送参考链接，或者直接描述想要的感觉，例如简洁商务、深色科技、杂志排版；也可以说明想保留或避开的元素。我会据此调整，整理成视觉方案和样板给你确认。”

The user confirms the global visual language in ordinary conversation. Record the
actual choice in style.md; the user need not read Markdown, choose component IDs,
approve tokens, or confirm the specification again. A clear adoption instruction
or delegation remains valid. Do not infer a choice from a file, preview click, or
completed build. If samples cannot be rendered, disclose that condition, present
understandable visual proposals, and honor the user's actual choice; later
implementation checks do not automatically create a new user approval round.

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
   body-region bounds, main-content scale/anchors, top/bottom whitespace distribution, peer spacing/alignment and exceptions; follow [layout-composition.md](layout-composition.md). Also note recurring layout patterns, chart conventions, icon style, line weight, and the
   use of imagery. Distinguish repeated rules from one-off decorations.
4. **Translate observations into rules.** Write concise instructions that another
   model can execute. Describe transferable typography, color roles, graphic
   conventions, and spacing instead of vague labels such as “professional” or
   “techy”. The model applies that language to each slide with its own
   content-specific composition, preserving information under the approved policy.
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
   show it as part of the global choice if unresolved. If the global direction is
   already chosen, use the existing authority and check fidelity without another
   technical-specification approval.

## Persist components before generation

Use the fixed [v2 native components](native-runtime.md), persist executable tokens
and page bindings in `deck.json`, and keep required assets beside it. Reuse the selected
native representative page and its sample lock. New components need a reusable
implementation, not only a definition. Do not add a mandatory `components.json` or
another approval when the selected sample already supplies the implementation.

## `style.md` output standard

Use [style-output-template.md](style-output-template.md) as the concise authoring standard.
Write a self-contained design specification covering approved direction and evidence,
visual language, tokens, typography, grid/whitespace, narrative relationships,
semantic graphics, reusable page/component mapping, exclusions with alternatives,
and generation/QA rules. Include a concise execution brief for the downstream model.
A palette and a few generic adjectives are insufficient. Preserve the example's
level of specificity while adapting its visual choices to the user's actual plan.
Do not copy its business-specific references, blue palette, STAR or three-page case
structure into unrelated decks. Show the user the concise proposal and sample, not
a form they must fill or a technical checklist they must approve line by line.

Only include layout families that fit the manuscript. A style reference does not
authorize copying another deck's wording, proprietary artwork, or company-specific
data. Borrow visual principles and rebuild them around the user's own content.
