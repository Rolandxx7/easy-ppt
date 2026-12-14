# Easy PPT

**Turn ideas into content, and content into a presentation.**

Refine the slide content, choose a style using a real sample, and generate an editable PowerPoint.

By [dipdip](https://github.com/Rolandxx7) · [中文](README.md) · [MIT License](LICENSE)

![Easy PPT: content, visual direction, and editable PowerPoint](assets/easy-ppt-cover.png)

Easy PPT is an AI Skill for creating presentations. Start with a topic, or bring documents, notes, an existing deck, and visual references. The agent helps organize the content, design the slides, and generate and check the PowerPoint. You provide feedback and approve the content and visual direction.

## Get started

Install in an agent that supports Skills:

```bash
npx skills add Rolandxx7/easy-ppt
```

Choose your agent when prompted, then describe what you need:

> Use easy-ppt to prepare a product manager interview presentation. I have a few project documents to share.

> Turn these materials into an eight-slide product introduction for customers.

> The content is ready. Use this reference to make a presentation with clear diagrams and generous whitespace.

You do not need a finished manuscript, a design specification, or generation code. Available features depend on your agent's file-handling and tool-execution capabilities.

## Three steps to your presentation

| Step | What the agent does | What you do |
|---|---|---|
| **1. Refine the content** | Clarifies the purpose, audience, perspective, and page count; combines your materials; drafts every slide in chat | Review, request changes, and approve |
| **2. Confirm the global style** | After manuscript approval, shows deck-wide visual systems on the same representative page, with samples, reasons, and a recommendation | Confirm the global direction, request a change, or share a reference |
| **3. Design and deliver** | Designs each page under the chosen visual language, then generates, checks, and repairs the deck | Open the result, edit it, or request adjustments |

The title slide counts toward the agreed total by default. Each page uses the structure its content needs: a statement, process, comparison, chart, or explanation. Review the manuscript together in chat rather than filling out a form for every slide.

The usual two approval points are the complete manuscript and the deck-wide visual style. The sample demonstrates that language; the model chooses each page's composition. After selection it proceeds without page-by-page approval or another start confirmation. Existing approvals and explicit delegation remain valid.

Already have a template or a chosen direction? Share it. You can also ask the agent to make the design decisions.

## Make information easier to understand

- **Start fresh or continue existing work.** Begin with a topic, combine multiple files, rework an old deck, or update individual pages.
- **Preview your actual content.** Style samples use the same approved page and the same generation implementation as the final slides.
- **Give graphics a purpose.** Real relationships become processes, comparisons, merges, feedback loops, metrics, and charts, supported by concise labels and necessary explanations.
- **Keep the facts intact.** Condensed wording preserves values, units, qualifications, and independent facts. Unsupported data and relationships are not added.
- **Keep editing after delivery.** Core text, shapes, tables, and charts remain editable; photos and illustrations remain image assets.

## When to use it

Product introductions, work updates, project reviews, interviews, promotion presentations, technical proposals, and other tasks that turn scattered materials into a clear presentation.

Share a PPT, PDF, screenshot, image, or a preference such as “simpler,” “more visual,” or “suitable for a formal review.” The agent proposes a design based on your content and available tools. Confirm special effects and complex layouts through the actual sample.

## What you receive

- An editable `.pptx` named for your presentation.
- A body-slide sample to review during style selection.
- Actual slide previews when rendering is available, plus a brief account of checks and any remaining limitations.

If the environment cannot render PowerPoint files, the agent identifies what remains unverified. Font availability and the application used to open the file can affect the final appearance.

<details>
<summary>Development and runtime</summary>

`plan_deck.py --init` inventories sources without selecting bullet lists or page layouts. A source draft cannot be rendered. The agent first chooses the page's job and visible evidence using the [design process](references/design-process.md), then builds a complete native [canvas](references/authored-pages.md) or reuses regional components. The shared engine executes and checks the actual objects; existing v3 inputs remain compatible. Users do not fill these fields.

Default generation requires Python 3.9+, python-pptx, and Pillow. See [requirements.txt](requirements.txt) for optional extraction dependencies. Previews can use the host’s background slide export or an authorized isolated environment. Local rendering requires LibreOffice, Poppler, and available fonts.

These commands are for agents and developers; users do not need to run them:

```bash
python scripts/plan_deck.py --init topic/outline.md --output topic/style.md
python scripts/plan_deck.py --native-catalog
python scripts/make_style_samples.py topic/style.md --page 4 --directions topic/directions.json --output-dir topic/candidates
python scripts/confirm_style.py topic/style.md --index topic/candidates/sample-index.json --option B --evidence "Actual visual choice and context"
python scripts/build_deck.py topic/style.md --output topic/presentation.pptx
python scripts/check_deck.py topic/presentation.pptx --require-full
python scripts/render_pptx_preview.py topic/presentation.pptx --contact-sheet
```

Check content relationships before building and reference the actual selected style and sample. See the [Skill entry](SKILL.md), [content input](references/content-input.md), [agent examples](references/model-playbook.md), and [styles and samples](references/executable-style.md).

Examples: [product introduction](examples/cases/product-intro/content.json), [operating review](examples/cases/operating-review/content.json), [technical proposal](examples/cases/technical-proposal/content.json), and [dense content](examples/cases/dense-manuscript/content.json). Example values are for demonstration.

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
node tests/test_style_gallery_client.js
python tests/validate_design_pipeline.py --output /tmp/easy-ppt-validation
# Optional: supported OS sandbox + LibreOffice/Poppler
python tests/validate_review_pipeline.py --output /tmp/easy-ppt-review-validation
```

</details>

## License

This project uses the [MIT License](LICENSE). Resource and dependency licenses are listed in [Third-party notices](THIRD_PARTY_NOTICES.md).

Interaction rules: [three-stage interaction](references/interaction-flow.md).

Implementation scope and validation: [3.6.2 status](references/optimization-status.md), [complete-deck comparison](references/design-workflow-benchmark.md), [quality review and isolated execution](references/quality-review.md).
