# Easy PPT

**Confirm the content, choose a visual language, then generate an editable PPTX.**

By [dipdip](https://github.com/Rolandxx7) · [中文](README.md) · [MIT License](LICENSE)

![Easy PPT — content, visual language and editable output, by dipdip](assets/easy-ppt-cover.png)

Easy PPT is an agent skill for turning a topic or source materials into an editable presentation. Users do not need to prepare a slide manuscript, write a design specification or run generation code.

## Get started

```bash
npx skills add Rolandxx7/easy-ppt
```

Let the Skills CLI select the target agent's supported directory. A shared project installation can use `.agents/skills/easy-ppt/SKILL.md`; agent-specific skill directories are also supported.

Then ask naturally:

> Help me make an interview presentation using these project documents.

> Turn these materials into an eight-slide customer presentation.

> Use this template as a reference, with meaningful diagrams and generous whitespace.

## Three stages

| Stage | What the agent does | What you confirm |
|---|---|---|
| **Content** | Clarifies missing essentials: page count, perspective, audience and materials; presents each slide's title, lead and body directly in chat | Information, logic and slide order |
| **Visual direction** | Shows alternative treatments of the same page, accepts templates or descriptions, and writes `style.md` | The visual sample, text condensation and graphics strategy |
| **Editable PowerPoint** | Uses callable host slide tools first, otherwise builds locally; inspects the actual exported PPTX | The finished presentation and any requested revisions |

Content approval does not automatically approve a visual style. Existing explicit choices and visual delegation are respected.

## Information becomes visual expression

The manuscript defines the information and logic, not mandatory on-screen paragraphs. The selected style determines how explanations become concise labels, semantic diagrams or fuller text. Facts, values, units, qualifications and explicitly protected wording remain intact.

Without a selected direction, the host model derives a broader pool of concrete visual styles from the approved manuscript and recommends its three highest-confidence eligible, distinct styles. Independent semantic graphics, complementary text, open composition, restrained color and coherent spatial hierarchy are shared across all candidates, not one fixed slot alongside balanced and text-only modes. Self-assessed confidence supports relative ranking; it is not a calibrated success probability. Users can upload PPT, PDF, images or an existing specification, share links, or describe their preferences.

Typography, spacing, whitespace and color roles are derived from the current content, viewing context and brand/reference. Guardrails provide consistency; presets are starting points, not fixed parameter sets. Validate a real-content sample and reuse the confirmed tokens across the deck with explicit page-type exceptions.

## Complete comparisons and clear choices

- Each direction uses one representative content page; no need to generate multiple full decks.
- Code packages a complete overview image, unchanged full-resolution originals and a stable A/B/C option registry. Images are fitted without cropping.
- The optional preview page supports zoom and stacks vertically on narrow screens.
- The agent guides and interprets actual chat replies, including mixed choices such as “A's layout with B's colors.” Local preview clicks do not submit selections.
- The library includes 34 design recipes and 12 original-author sample images, with [source and license notices](THIRD_PARTY_NOTICES.md). Custom references remain welcome.

Graphic expression is a per-page implementation requirement: define the message and source information carried by a figure, bind actual editable parts and spatial encodings, then inspect the exported PPTX and independently read the rendered graphic. A diagram label, copied paragraph cards or a decorative icon do not establish compliance.

## Generation and verification

Both native and local paths must produce an actual editable PPTX. Text, tables, charts and semantic diagrams use editable objects where supported; independent photos and illustrations may remain images.

Checks cover information mappings and final visible copy, actual PPTX geometry, and rendered visual review. Layout specifications define body regions, content scale and anchors, alignment and spacing. Condensation triggers recomposition; intentional top alignment, asymmetry and whitespace are preserved.

Mechanical checks do not prove semantic or aesthetic correctness. The model must inspect actual PPTX renders. If rendering is unavailable, visual QA remains explicitly unverified; HTML and image sketches do not establish final PPTX fidelity.

## For developers

- [SKILL.md](SKILL.md): entry point, workflow and delivery requirements.
- [references/](references/): content, style, composition and verification guidance.
- [scripts/](scripts/): extraction, comparison packaging, generation and checks.
- [assets/](assets/): cover and visual references.
- [tests/](tests/): script regression tests.

Local tools use Python 3.9+. Install dependencies as needed:

```bash
pip install python-pptx beautifulsoup4 lxml pillow python-docx pypdf
```

Local final-PPTX rendering additionally needs LibreOffice and Poppler, or an actual PPTX renderer supplied by the host.

```bash
python -m unittest discover -s tests -v
node tests/test_style_gallery_client.js
```

See [rendering responsibilities](references/rendering-contract.md), [page composition](references/layout-composition.md) and [workspace conventions](references/workdir.md).

## Author and license

Created and maintained by **[dipdip](https://github.com/Rolandxx7)**. Released under the [MIT License](LICENSE). Imported visual resources retain their [original notices](THIRD_PARTY_NOTICES.md).

Style samples now record a visual concept and a review of hierarchy and redundant
explanations before recommendation. After selection, the agent checks an actual
editable pilot using host capabilities first, preserves the original selected image
as an independent benchmark, and reuses the verified implementation. Final checks
include that benchmark; geometry and hashes do not prove aesthetic correctness.
