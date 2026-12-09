# Rendering Responsibility Contract

Use this at stage 3, after the user has approved `outline.md` and `style.md`. The
Skill owns the complete build. Choose the renderer from the capabilities present in
the current host; do not ask the user to choose or execute anything.

Resolve conflicts in this order: **the user's explicit requirements and approved
`style.md` → the selected renderer's actual capabilities → Skill defaults where the
first two sources are silent**. Visual-taste rules are defaults, not overrides for
an approved style. Converter constraints apply only when using that converter.

## Who does what

| Work | Model / agent | Native slide component or Skill code |
|---|---|---|
| Understand the audience, argument, and approved page copy | Owns this semantic judgment | Must not rewrite or invent content |
| Translate `style.md` into a layout for each page | Owns composition: choose layout family, visual hierarchy, and how the approved copy maps to objects | A native component may assist in rendering; local code receives explicit layout instructions and does not infer design from prose |
| Keep style consistent across pages | Extracts renderer-ready tokens and recurring rules from `style.md`; applies them to every page | Reuses exact fonts, colors, sizes, spacing, and object styles when building |
| Create the deck | Calls an available native component directly, or authors the local slide specification (`slides.html`) | Native component creates its presentation artifact; local `html2pptx.py` / `python-pptx` deterministically creates editable PowerPoint objects |
| Check delivery | Reviews the actual rendered PPTX pages, fixes mismatches, and repeats generation | `validate_deck.py --strict` checks local HTML source; `verify_handoff.py` compares ordered text from the final PPTX; `render_pptx_preview.py` renders final pages to images |

The model is responsible for decisions that need visual or semantic judgment. Code
is responsible for repeatable conversion, exact application of explicit values,
mechanical checks, and file output. Do not expect a converter to read `style.md` and
invent a good layout. Do not let a native component silently replace approved wording
or values. The local HTML preview is only a layout sketch; visual QA must use pages
rendered from the actual PPTX.

## Reuse saved components

Read the component definitions and assets linked by `style.md` before composing.
Follow [component-library.md](component-library.md): save a renderer implementation,
instantiate shared components by ID with approved manuscript copy, and retain the
representative PPTX sample plus implementation mapping in `component-build.md`.
Pass these resources to native tools as well as local builders. The bundled HTML
converter does not read component definitions; the model-authored builder expands
them into supported objects. Verify the sample and final pages against the source
references, and distinguish saved definitions from implemented and checked components.

## Two renderer paths

### A callable native presentation component is available

First establish the current authoring/export capabilities using
[handoff.md](handoff.md). Tool names alone do not qualify. A native result must yield
an actual retrieved PPTX with editable objects; otherwise switch to local generation.
The Skill passes the approved `outline.md` and `style.md` directly to the component,
requests editable slide objects and a native preview, and saves or exports the
resulting `.pptx` to the topic directory. The model and component may collaborate on
composition, but `outline.md` remains the exact copy contract and `style.md` remains
the visual contract. Run `verify_handoff.py`, inspect the actual preview, and revise
the deck through the component or regenerate locally if it cannot meet the contract.

### No callable native presentation component is available

The model translates each page into explicit geometry and supported elements in
`slides.html`, applying the values and per-page patterns in `style.md`. The Skill then
runs `validate_deck.py --strict` and `html2pptx.py`; those scripts convert the
specified geometry to editable PowerPoint objects and report mechanical issues. Then
run `verify_handoff.py` on the generated PPTX and use `render_pptx_preview.py` to
render page images from that actual file. If the layout needs editable objects
outside the converter schema, the model writes a `python-pptx` implementation and
the agent runs it. Save the builder source and invocation in the topic directory,
then use the same PPTX text and image checks. The model inspects the final images and
corrects the slide specification or source spec before delivering `演示标题.pptx`.

## Enforce the approved aesthetic

When the approved sample came from image generation, follow
[image-ideation.md](image-ideation.md): use the selected sample as a stable visual
baseline, preserve its intended composition rather than text glitches, and rebuild
text, tables, charts and semantic diagrams as editable objects. Extract/generate
independent image assets only where needed; never deliver the whole sample bitmap
as the slide. Compare actual PPTX renders with the chosen baseline before delivery.

Before building, read the approved visual direction and sample in `style.md`, plus
its full design system, semantic graphics library, page/component mapping and rule
checklist as organized in [style-output-template.md](style-output-template.md).
Translate each choice into a rule with an ID, scope, implementation and visual check;
map applicable rule/component IDs to each page. For example, graphics-as-language
requires a meaningful visual relationship, not identical text cards with decorative
icons; spaciousness requires clear margins, group separation and a limited focal
hierarchy, not smaller text squeezed into more boxes. Use the user's chosen direction,
including text-led designs when selected, rather than adopting these examples by default.

After rendering, save `style-qa.md` in the topic directory: for each page, record
applicable rule IDs, actual PPTX image path, pass/mismatch/unverified, and necessary
correction. Compare with the approved sample and concrete geometry where available.
Do not invent a computed “aesthetic score” or claim automated whitespace verification
from visual judgment. A successful conversion or matching color tokens is insufficient.
Correct mismatches and regenerate all affected pages before delivery; if the style
cannot be met, disclose the limitation and obtain approval of a concrete adaptation.
Unrendered pages stay unverified. Content or page-count changes still return to the
manuscript stage; whitespace is not permission to remove approved copy.

## Fidelity gates

- **Copy fidelity:** all visible copy comes from the approved title, lead, and body.
  Reflowing or splitting copy across editable objects is allowed; paraphrasing,
  omitting, changing numbers, or adding factual claims is not. Phrase coverage is not
  equality: ordered text comparison must have zero differences. If the PPTX contains
  text the extractor cannot read (such as a native chart label), report it as
  unverified and inspect the rendered page; do not call it an automated pass.
- **Style fidelity:** follow measured/observed rules and exact values in `style.md`.
  Compare the actual rendered pages with its representative preview or references;
  do not treat a successful file conversion as proof of visual fidelity.
- **Editability:** text, tables, charts, labels, and diagrams remain editable objects
  where supported. Never flatten a whole page into a bitmap to imitate a style.
- **Corrections:** fix copy in `outline.md`, design rules in `style.md`, and per-page
  composition in `slides.html` or the native deck. Then regenerate the deck and rerun
  checks; do not patch only the final rendered artifact. A change to approved title,
  lead, body, or page count must return to stage 1 for user review and approval. A
  change to confirmed visual rules must return to stage 2 for user approval.

If a style rule cannot be represented by the selected renderer, make a specific
editable approximation and disclose it. If that approximation would materially
change the approved style, switch to the other renderer path when available.
