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

## Validate the selected sample before the full build

Follow [sample-fidelity.md](sample-fidelity.md): retain the original selected image
as the independent anchor. Use the host's editable slide/object/template tools and
actual PPTX renderer to realize the representative page first. Export the sample,
inspect it against the original, save the reusable implementation, and run the pilot
check before instantiating the full deck. Reuse an existing verified editable sample.
A matching new render plan does not excuse changing the selected composition.
If the host cannot implement it, try an available host method or the local builder;
show a concrete alternate sample for approval only if a material change is required.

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
- Treat visual/balanced pages as mandatory graphic transformations. The visual
  specification identifies the main message, source information replaced by graphics,
  editable object bindings and spatial encodings. Build those structures first;
  never satisfy this with copied text cards or decorative icons.
- Use planned visible_text as the ONLY on-screen text contract. The original
  manuscript is validation-only background; do not render its paragraphs by default.
- Name real shapes/groups according to visual.bindings (or export stable IDs for
  binding). Missing actual graphics or wrong spatial relations fail final checks.
- outline.md defines approved information, logic and page count. style.md defines the
  confirmed expression strategy. Follow render-plan.json for exact on-screen copy
  and its information-to-object mapping; do not copy every manuscript paragraph.
- In visual/balanced mode, use the planned concise labels and meaningful editable
  diagrams. Preserve every independent fact, value, unit, qualification, role,
  time period and planned-vs-achieved distinction. Never invent claims or relations.
- Preserve explicitly protected phrases verbatim and titles by default. Use verbatim
  mode only when selected; in that mode all manuscript copy remains visible.
- Keep text, diagrams, tables and charts as native editable objects. Images may be
  independent photos/illustrations/assets, never a flattened full slide.
- If preserving information requires changing the argument, facts or page count,
  return to the manuscript stage. Authorized expression edits need no extra gate.

STYLE RULES
- Retain the original selected visual in style-anchor.json as the benchmark. Reuse
  the checked editable pilot implementation recorded in style-realization.json.
  Preserve its critical composition/visual grammar; a new plan is not permission
  to replace the approved design with a default table or text-card template.
  Adapt other page families semantically while retaining the global visual system.
- Apply the supplied layout.json body regions, group scale/anchors and peer relations. Recalculate after condensation. Preserve intentional asymmetry/top alignment. Name actual groups/shapes for binding; final PPTX geometry and optical balance must both be inspected.
- Priority: user's explicit requirements and approved `style.md` first; actual
  renderer constraints second; skill defaults only where neither specifies a choice.
- Apply the exact values and per-page rules in the approved style specification.
- Treat the approved expression, whitespace, density and exclusions as constraints.
  Map them to each page and compare the actual PPTX with the approved sample; do not
  replace them with your preferred preset or satisfy graphics-led requests with
  decorative icons alone. Record mismatches and corrections in style-qa.md.
- Reuse the supplied component IDs, geometry, assets, and page bindings. Instantiate
  editable objects with planned on-screen copy; keep reference screenshots for comparison.
  Preserve reusable layouts/groups or a rebuildable implementation when supported.
- If an effect is unavailable in your template system, approximate it with the
  closest supported effect and list the approximation at the end.
- Do not replace the approved style with default visual conventions. If an
  approximation would materially change the style, export an editable PPTX by the
  local path instead.

RENDERING SPECIFICATION — BUILD THESE OBJECTS AND ONLY THEIR PLANNED COPY

<INCLUDE render-plan.json WITH PER-PAGE VISUAL DESIGN, OBJECT BINDINGS AND VISIBLE_TEXT>

<PASTE THE FULL style.md HERE>

<INCLUDE layout.json WITH PAGE REGIONS, CONTENT GROUPS AND GEOMETRY TARGETS>

<INCLUDE LINKED components.json, REQUIRED ASSETS, ORIGINAL SELECTED IMAGE,
 style-anchor.json, style-realization.json, AND CHECKED REUSABLE IMPLEMENTATION>

VALIDATION-ONLY BACKGROUND — INFORMATION SOURCE, NOT PARAGRAPHS TO LAY OUT

<PASTE THE FULL outline.md HERE FOR FACT/CONDITION CHECKING ONLY>

BEFORE YOU FINISH, verify and report:
1. Every page from the specification exists, in the same order
2. Actual main graphics contain the bound editable objects and spatial encodings;
   independent reading of the main graphic conveys the intended information.
   Visible text matches render-plan.json; actual rendered diagrams and text preserve
   all approved information and match the selected expression strategy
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

Use the shared [content-expression.md](content-expression.md) workflow: create the
information-to-object plan before generation, read back the final PPTX and render
its actual pages, then inspect every page against source information and style.
Record the actual model review in content-review.json and style-qa.md.

```bash
python scripts/render_pptx_preview.py 演示标题.pptx --output-dir pptx-preview
python scripts/verify_handoff.py 演示标题.pptx --outline outline.md --style style.md --plan render-plan.json --review content-review.json --layout layout.json --layout-report layout-report.json --anchor style-anchor.json --realization style-realization.json
```

The script checks planned on-screen copy, mapping and review freshness, not semantic
truth. Extraction-limited chart pages require model inspection of all page text and
labels in the actual render. Missing rendering means visual/information QA remains
unverified. Correct mismatches and regenerate; if the component cannot export an
editable PPTX or honor the plan/style, build locally.
