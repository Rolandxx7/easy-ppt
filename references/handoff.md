# Handoff to a Native Presentation Tool

Use this when the current host exposes a callable native presentation component.
The agent must invoke the component itself after the user approves `outline.md`
and `style.md`, then save or export the resulting deck to the topic work directory.
This is an internal tool-use procedure, not a prompt for the user to copy or run.

The reason this path exists: native tools are good at visuals but treat the
user's request as a loose brief. They have no idea who is speaking, who is
listening, what the argument spine is, or which wording is non-negotiable.
`outline.md` and `style.md` supply exactly what is missing. This template turns
them into a strict contract.

## When to use which delivery path

| Situation | Path |
|---|---|
| The host exposes a callable native presentation component | **This path** — invoke it directly with the approved specifications |
| No callable native component is available | The Skill builds the deck locally with `html2pptx.py` or `python-pptx` |

Select the path by inspecting the tools available in the current host. Do not ask the
user to choose a renderer or perform any generation steps. The three-stage workflow
is identical in all cases; only the rendering step changes. Follow the shared
[rendering responsibility contract](rendering-contract.md): the model owns semantic
and visual decisions; the native component creates the artifact and the Skill runs
content and visual QA.

## Establish actual capability, then verify the result

Inspect currently exposed tools and their documented operations before choosing the
native path. A tool named “slides” or a reference to an installed plugin is not
proof of a callable authoring/export capability. Use relevant capability discovery
when available; do not invent tool methods or assume access to an unavailable app.

| Check | Before generation | After invocation |
|---|---|---|
| Callable now | An exposed authoring tool is available under current access, rather than an installation guide or hypothetical integration. | The call is accepted and the reported job reaches completion; an accepted job ID alone is not delivery. |
| Specification input | The documented interface can receive the approved copy and visual constraints, plus necessary components/assets. | Inspect the resulting content and style; passing a brief does not prove the tool followed it. |
| Editable output | Native text, shapes, tables/charts as needed are supported, not only raster slide images. | Read back the actual exported PPTX objects; “editable” in a product description is insufficient. |
| Obtainable PPTX | A documented save/export/download path provides the actual PPTX bytes. | Retrieve and save the file under the agreed presentation title. A viewer URL, screenshot, HTML or PDF is not the requested PPTX. |

Do not generate a disposable full deck just to probe a tool. Establish feasibility
from documented capabilities, then use the requested build (or the already needed
representative sample) to verify the result. Reuse an existing file when export has
already succeeded; inspect uncertain outcomes before retrying to avoid duplicates.

If any required operation is absent, access is unavailable, export is unsupported,
or the output is image-only, switch to the local path automatically. For a transient
error, a bounded retry or targeted repair is reasonable; do not repeat the same
failing call without new evidence. Persistent failure or inability to honor the
confirmed design triggers the local fallback. Retain useful assets and approved
specifications and finish the file yourself; do not stop at a handoff prompt or
ask the user to choose a renderer, install a plugin, or run scripts as the fallback.
Follow actual permission requirements if an action needs user authorization; do
not treat discovering a tool as a grant of new access.

Actual PPTX rendering is a separate capability. Use the host's renderer or the
local renderer for final visual inspection. If neither can render, retain the
output but report visual QA as unverified rather than equating export with a pass.
If both authoring paths are genuinely unavailable, state the concrete blocker and
what was produced; never claim a PPTX was generated when no file was obtained.

## The handoff prompt

Pass the block below as the generation brief to the native component, inserting the
full contents of `outline.md` and `style.md`, plus the linked component definitions,
page bindings, representative sample, and required assets. Follow
[component-library.md](component-library.md) for saving the implementation and its
limitations. Call the component directly; do not
present this prompt as a user task.

```text
Build a PowerPoint deck from the specification below. This is a contract, not
inspiration. Follow it exactly.

CONTENT RULES
- Every page's text content from the specification must appear, word for word —
  no paraphrasing, shortening, summarizing, or adding text. The specification gives
  WHAT each page says; the STYLE RULES decide HOW it is presented. Text may stay as
  text or be carried by a graphic (list, card, table, timeline, infographic, quote,
  etc.), depending on the style. Turn some text into a graphic only when the style
  calls for it — not all text needs to become a graphic. When text is carried by a
  graphic, the wording itself still appears.
- Use each page's title, lead, and body as the complete content specification. Choose
  a fitting visual treatment without adding review fields or changing approved copy.
- Never invent a number or factual claim. If a material gap remains, return to the
  manuscript stage and resolve it before generation.
- Keep titles, body copy, tables, charts, and diagrams as native editable PowerPoint objects whenever the tool supports them. Do not render a whole slide to a single image. Images are appropriate for photos, logos, and visual assets that are inherently raster.
- Preserve any source wording explicitly included in the approved body. Do not
  silently change units, time periods, denominators, or qualifications.
- Preserve the approved title exactly; do not rewrite it to fit a preferred title
  convention.

STYLE RULES
- Priority: user's explicit requirements and approved `style.md` first; actual
  renderer constraints second; skill defaults only where neither specifies a choice.
- Apply the exact values and per-page rules in the approved style specification.
- Treat the approved expression, whitespace, density and exclusions as constraints.
  Map them to each page and compare the actual PPTX with the approved sample; do not
  replace them with your preferred preset or satisfy graphics-led requests with
  decorative icons alone. Record mismatches and corrections in style-qa.md.
- Reuse the supplied component IDs, geometry, assets, and page bindings. Instantiate
  editable objects with manuscript copy; keep reference screenshots for comparison.
  Preserve reusable layouts/groups or a rebuildable implementation when supported.
- If an effect is unavailable in your template system, approximate it with the
  closest supported effect and list the approximation at the end.
- Do not replace the approved style with default visual conventions. If an
  approximation would materially change the style, export an editable PPTX by the
  local path instead.

SPECIFICATION

<PASTE THE FULL outline.md HERE>

<PASTE THE FULL style.md HERE>

<INCLUDE LINKED components.json, REQUIRED ASSETS, AND REPRESENTATIVE SAMPLE>

BEFORE YOU FINISH, verify and report:
1. Every page from the specification exists, in the same order
2. Text content matches the specification word for word
3. Colors, font sizes, and margins follow the style specification
4. All deviations or approximations are listed explicitly
5. Text and diagrams remain editable objects rather than flattened slide images
```

## Why this works

The three-stage method stays in charge of **what to say, in what order, in whose
voice, and in what visual language**. The native tool becomes a renderer instead
of an author. The two sources of truth remain `outline.md` and `style.md` even
though the deck was rendered elsewhere — revisions still start there, and the
same specification can be handed to a different tool later without drift.

## QA after native generation

Text-level QA is automatic — `verify_handoff.py` reads the produced pptx and checks
page count and ordered text equality against `outline.md`:

```bash
python scripts/verify_handoff.py 演示标题.pptx --outline outline.md
```

Phrase coverage is informational; the exact ordered text comparison must also have
zero differences. If a component inserts, omits, duplicates, or changes copy, fix the
deck and rerun validation. When the verifier reports text it cannot extract (such as
some native chart labels), inspect those labels in the rendered page and record that
manual check.

Render the final PPTX to page images with
`python scripts/render_pptx_preview.py 演示标题.pptx --output-dir pptx-preview`, then
inspect every page against the approved style. A component preview is useful too, but
must represent the actual final PPTX. If no actual PPTX rendering is available, visual
QA remains unverified. If the component cannot export an editable PPTX or fails the
content/style checks, regenerate locally.
