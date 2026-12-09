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

The approved manuscript is the copy contract. The model can split a body across
editable objects for layout, but must not rewrite, omit, reorder meaning, or invent
text and data. The approved `style.md` is the design contract. Apply its exact values
and recurring patterns page by page.

## Build

1. Read the approved `<主题>/outline.md`, `<主题>/style.md`, and its linked component
   definitions and assets. Apply [component-library.md](component-library.md): save
   shared component functions and a reproducible builder, render the representative
   sample, and instantiate those components with approved copy throughout the deck.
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
     --outline <主题>/outline.md --preview <主题>/preview.html --strict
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

   Inspect every rendered page against the confirmed `style.md` and provided style
   references. Fix overflow, overlaps, missing/added/changed copy, and visual
   mismatches, then regenerate and repeat all checks. A clean HTML sketch or successful
   conversion alone is not a delivery pass.
6. Read back visible text from the final PPTX:

   ```bash
   python scripts/verify_handoff.py <主题>/演示标题.pptx --outline <主题>/outline.md
   ```

   Require zero text/page issues. If chart labels are reported as unverified,
   inspect them in `pptx-preview/` and rerun with `--acknowledge-visual-review` only
   after that inspection. This flag cannot suppress detected text differences.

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
