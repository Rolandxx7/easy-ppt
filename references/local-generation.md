# Local PPT Generation

Use this path automatically when the current host has no callable native
presentation component, or the native path is inaccessible, cannot export the
required editable PPTX, repeatedly fails, or cannot honor the confirmed specifications.
The Skill performs the generation and returns the finished
`.pptx`; the user should never be asked to run scripts, author slide HTML, or finish
the deck by hand.

## Responsibility boundary

The model reads approved `outline.md` and `style.md`, decides each page's layout,
translates the design into explicit element positions and supported HTML objects, and
inspects the rendered preview. Code does not infer visual design from `style.md` prose:
`validate_deck.py` checks the explicit slide specification, and `html2pptx.py`
deterministically converts it into editable PowerPoint objects. If the schema cannot
represent a required layout, the model writes a `python-pptx` builder and the agent
runs it; do not ask the user to make or run code.

The approved manuscript is the information contract, not a requirement to display
every word. Follow [content-expression.md](content-expression.md) to build
render-plan.json: the model condenses labels and expresses relationships graphically
within the confirmed style; code uses explicit copy/geometry and checks traceability.
Do not lose independent facts, qualifiers or values; respect protected wording.

Read [layout-composition.md](layout-composition.md): derive layout.json before building, name the actual body groups/shapes, recalculate geometry after condensation, then check final PPTX positions/scale/spacing through --layout. Do not pin all body content to example y coordinates.

Before rendering, run render_plan.py against the source/style. For visual/balanced
pages it now requires a per-page graphic design and actual object bindings. Build
from that graphic specification and visible_text, never by iterating outline lines
into text boxes. Name HTML objects with data-object-id or Python shapes with stable
names. If the converter cannot implement the selected semantic prototype, use the
Python builder; do not reduce a figure to more paragraph cards.

Before the full build, follow [sample-fidelity.md](sample-fidelity.md): preserve the
original selected visual, implement/export/render one editable pilot, inspect it
against that original, and save its reusable builder/template. Run the pilot check;
then generate the full deck by reusing that implementation. A newly authored layout
cannot authorize changing the selected composition. Local generation is the fallback;
use callable host authoring/editing/rendering capabilities first when suitable.

## Build

1. Read the approved `<主题>/outline.md`, `<主题>/style.md`, and its linked component
   definitions and assets. Apply [component-library.md](component-library.md): save
   render-plan.json, shared component functions and a reproducible builder, render the representative
   sample, and instantiate those components with planned on-screen copy throughout the deck.
   Follow the editable
   object and visual rules in [slide-patterns.md](slide-patterns.md).
2. Author `<主题>/slides.html` to the supported schema. Translate every page's title,
   lead, and body into an appropriate layout. Keep text, cards, shapes, tables, and
   diagrams as native PowerPoint objects; use images only for inherently visual
   assets such as photos or illustrations.
3. Run strict validation. The generated `preview.html` is a **layout sketch**, useful
   for checking explicit coordinates and rough hierarchy. It is not visual evidence
   for the final PowerPoint because browser and PowerPoint text layout can differ.

   ```bash
   python scripts/validate_deck.py <主题>/slides.html \
     --outline <主题>/outline.md --style <主题>/style.md --plan <主题>/render-plan.json --preview <主题>/preview.html --strict
   ```

4. Convert the validated HTML to the final file:

   ```bash
   python scripts/html2pptx.py <主题>/slides.html <主题>/演示标题.pptx
   ```

5. Render the actual PPTX pages:

   ```bash
   python scripts/render_pptx_preview.py <主题>/演示标题.pptx \
     --output-dir <主题>/pptx-preview
   ```

   Inspect every rendered page against original information, its object mapping and the confirmed `style.md` and provided style
   references. Fix overflow, overlaps, copy differing from the render plan, lost information or incorrect graphic semantics, and visual
   mismatches, then regenerate and repeat all checks. A clean HTML sketch or successful
   conversion alone is not a delivery pass.
6. Independently read the main graphic and necessary labels in each actual render before consulting the source paragraphs. If it does not communicate the relationship, fix the graphic and regenerate. Record visual_reading and the real per-page model review in content-review.json (schema in content-expression.md), then check final visible text and mapping:

   ```bash
   python scripts/verify_handoff.py <主题>/演示标题.pptx --outline <主题>/outline.md --style <主题>/style.md --plan <主题>/render-plan.json --review <主题>/content-review.json --layout <主题>/layout.json --layout-report <主题>/layout-report.json --anchor <主题>/style-anchor.json --realization <主题>/style-realization.json
   ```

   Require zero text/page issues. If chart labels are reported as unverified,
   inspect all page copy and labels in `pptx-preview/` and record that review. Mapping
   coverage does not prove semantic preservation; do not use the legacy acknowledgement
   flag as a substitute for the per-page review.

## When the HTML converter is not enough

For the `python-pptx` fallback, save the generator as `<主题>/build_deck.py` and keep
its exact invocation in the handoff notes. After generation, run the same
`verify_handoff.py` and `render_pptx_preview.py` commands above; do not apply HTML
validation to a Python builder.

The bundled converter supports a deliberately small set of editable objects. If the
approved style needs an object or layout it cannot represent, create that PPTX with
`python-pptx` instead of flattening the slide or stopping at instructions for the
user. The agent still owns the build and final delivery. Be transparent about any
visual approximation the implementation cannot reproduce.

If `soffice` or `pdftoppm` is unavailable, use an actual PPTX rendering capability
provided by the host. If neither is available, mark visual QA as unverified and do
not claim full validation.

For decks over 12 slides, author in batches of 4–6 slides while appending them to the
same `slides.html`; then run the full validation, conversion, and final-PPTX review.
